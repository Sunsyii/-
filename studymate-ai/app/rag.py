"""RAG 增强链路：查询理解 → 混合检索 → 引用约束生成 → 置信度/拒答 → 调试。

P3 的旧字段（answer / sources[docId,docName,page,snippet] / knowledgePoints / model）
保持不变，同时追加 confidence、refused、queryAnalysis 等可解释字段。
"""
from __future__ import annotations

import logging
import re
import time
from collections import deque
from typing import Any, Dict, List, Optional, Sequence

from . import knowledge, llm, models, prompts
from .config import settings
from .result import (
    MSG_AI_BUSY,
    MSG_DOC_NOT_FOUND,
    MSG_MODEL_FORMAT,
    MSG_PARAM_ERROR,
    BizError,
)
from .schemas import (
    ChunkPreviewRequest,
    DocQaData,
    DocQaRequest,
    RagDebugData,
    RagDebugHit,
    RagDebugRequest,
    RagMetaRequest,
    RagReindexRequest,
    SourceItem,
)
from .textutils import dedupe_keep_order, snippet, tokenize, truncate
from .vectorstore import Hit, store

log = logging.getLogger("studymate.rag")

# 轻量请求日志（只保存在内存中，Java 管理端可按需读取；不记录密钥与完整原文）
_REQUEST_LOGS: deque = deque(maxlen=300)


def _record_log(kind: str, query: str, **extra: Any) -> None:
    entry = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "kind": kind,
        "query": truncate(query or "", 120),
    }
    entry.update(extra)
    _REQUEST_LOGS.appendleft(entry)


def recent_logs(limit: int = 60) -> List[Dict[str, Any]]:
    return list(_REQUEST_LOGS)[: max(1, min(int(limit or 60), 200))]

_CITE_RE = re.compile(r"\[(\d{1,3})\]")
_REFUSAL_RE = re.compile(r"(根据当前资料无法确定|根据当前资料无法回答|当前资料无法确定|当前资料不足|资料中没有(?:相关|足够)内容)")
_INTENTS = ("概念理解", "对比辨析", "计算求解", "应用分析", "事实查询")
_PRONOUNS = ("它", "它.", "这个", "那个", "上述", "该", "这项", "这些", "这种", "此", "其")


# --------------------------------------------------------------------------- 基础工具
def _history_items(history: Sequence[Any], question: str) -> List[dict]:
    result: List[dict] = []
    for item in history or []:
        if isinstance(item, dict):
            role = str(item.get("role") or "user")
            content = str(item.get("content") or "").strip()
        else:
            role = str(getattr(item, "role", "user") or "user")
            content = str(getattr(item, "content", "") or "").strip()
        if not content or role not in ("user", "assistant"):
            continue
        result.append({"role": role, "content": content})
    # 兼容调用方把当前问题也塞进 history 的情况
    if result and result[-1]["role"] == "user" and result[-1]["content"].strip() == question.strip():
        result = result[:-1]
    return result[-8:]


def _history_lines(history: Sequence[dict]) -> List[str]:
    lines: List[str] = []
    for item in history:
        who = "学生" if item["role"] == "user" else "助手"
        lines.append(f"{who}：{truncate(item['content'], 500)}")
    return lines


def _doc_catalog(doc_ids: Sequence[int]) -> tuple:
    docs: List[dict] = []
    for doc_id in doc_ids:
        doc = store.get_doc(int(doc_id))
        if doc:
            docs.append(doc)
    lines: List[str] = []
    for doc in docs:
        points = "、".join(str(p) for p in (doc.get("knowledgePoints") or [])[:10])
        meta = "；".join(
            item for item in (
                f"课程={doc.get('course')}" if doc.get("course") else "",
                f"章节={doc.get('chapter')}" if doc.get("chapter") else "",
                f"知识点={points}" if points else "",
            ) if item
        )
        lines.append(f"- 《{doc.get('title') or doc.get('docName')}》" + (f"：{meta}" if meta else ""))
    return docs, "\n".join(lines)


def _fallback_intent(question: str) -> str:
    q = question or ""
    if re.search(r"(区别|对比|比较|异同|不同|相同)", q):
        return "对比辨析"
    if re.search(r"(计算|求|多少|几个|复杂度|公式|结果)", q):
        return "计算求解"
    if re.search(r"(应用|举例|例子|场景|怎么用|如何用|实现|设计)", q):
        return "应用分析"
    if re.search(r"(什么是|是什么|定义|概念|含义|原理|作用|为什么|为何)", q):
        return "概念理解"
    return "事实查询"


def _has_pronoun(question: str) -> bool:
    return any(p in (question or "") for p in _PRONOUNS)


def _match_doc_meta(question: str, rewritten: str, docs: Sequence[dict]) -> tuple:
    q_terms = {t for t in tokenize(f"{question} {rewritten}") if len(t) >= 2}
    scored: List[tuple] = []
    for doc in docs:
        hay = " ".join(
            [str(doc.get("title") or ""), str(doc.get("docName") or ""), str(doc.get("course") or ""),
             str(doc.get("chapter") or ""), " ".join(str(p) for p in (doc.get("knowledgePoints") or []))]
        ).lower()
        score = sum(1 for term in q_terms if term in hay)
        scored.append((score, doc))
    scored.sort(key=lambda item: -item[0])
    best = scored[0][1] if scored and scored[0][0] > 0 else None
    courses = sorted({str(doc.get("course") or "").strip() for doc in docs if str(doc.get("course") or "").strip()})
    chapters = sorted({str(doc.get("chapter") or "").strip() for doc in docs if str(doc.get("chapter") or "").strip()})
    course = str(best.get("course") or "") if best else (courses[0] if len(courses) == 1 else "")
    chapter = str(best.get("chapter") or "") if best else (chapters[0] if len(chapters) == 1 else "")
    matched_ids = [int(doc.get("docId")) for score, doc in scored if score > 0][:3]
    return course.strip(), chapter.strip(), matched_ids


def analyze_query(
    question: str,
    history: Sequence[dict],
    doc_ids: Sequence[int],
    *,
    model: Optional[str] = None,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    use_llm: bool = True,
) -> Dict[str, Any]:
    """查询理解：LLM 优先，失败时用规则兜底，保证不阻断 RAG 主链路。"""
    q = (question or "").strip()
    last_user = next((item["content"] for item in reversed(history) if item.get("role") == "user"), "")
    rewritten = q
    if _has_pronoun(q) and last_user:
        rewritten = f"结合上一轮问题「{truncate(last_user, 80)}」，{q}"
    intent = _fallback_intent(q)
    keywords = knowledge.heuristic_points(q, 8)
    kps = knowledge.heuristic_points(q, 3)
    used_llm = False

    docs, catalog = _doc_catalog(doc_ids)
    if use_llm and q:
        try:
            data = llm.chat_json(
                [
                    {"role": "system", "content": prompts.QUERY_UNDERSTANDING_SYSTEM},
                    {"role": "user", "content": prompts.query_understanding_prompt(
                        q, _history_lines(history), catalog[:2600]
                    )},
                ],
                temperature=0.1,
                timeout=settings.llm_kp_timeout,
                max_tokens=700,
                model=model,
                base_url=base_url,
                api_key=api_key,
            )
            llm_rewritten = str(data.get("rewrittenQuery") or data.get("rewritten_query") or "").strip()
            if llm_rewritten:
                rewritten = truncate(llm_rewritten, 800)
            llm_intent = str(data.get("intent") or "").strip()
            if llm_intent in _INTENTS:
                intent = llm_intent
            raw_keywords = data.get("keywords") or []
            if isinstance(raw_keywords, list):
                cleaned = knowledge.clean_points(raw_keywords, 8)
                if cleaned:
                    keywords = cleaned
            raw_kps = data.get("knowledgePoints") or data.get("knowledge_points") or []
            if isinstance(raw_kps, list):
                cleaned = knowledge.clean_points(raw_kps, 3)
                if cleaned:
                    kps = cleaned
            used_llm = True
        except Exception as exc:  # 查询理解只是增强，失败走规则兜底
            log.warning("查询理解模型调用失败，使用规则兜底：%s", exc)

    course, chapter, matched_ids = _match_doc_meta(q, rewritten, docs)
    return {
        "originalQuery": q,
        "rewrittenQuery": rewritten.strip() or q,
        "intent": intent,
        "keywords": dedupe_keep_order(keywords)[:8],
        "knowledgePoints": dedupe_keep_order(kps)[:3],
        "course": course,
        "chapter": chapter,
        "matchedDocIds": matched_ids,
        "usedLlm": used_llm,
    }


def _queries_for(analysis: Dict[str, Any], original: str) -> List[str]:
    queries = [original]
    rewritten = str(analysis.get("rewrittenQuery") or "").strip()
    if rewritten and rewritten != original:
        queries.append(rewritten)
    return queries


def _qa_knowledge_points(analysis: Dict[str, Any], question: str) -> List[str]:
    """分析阶段已经抽过知识点，这里不重复调用模型，只用词面兜底补足。"""
    points = [str(p) for p in (analysis.get("knowledgePoints") or []) if str(p).strip()]
    if not points:
        points = knowledge.heuristic_points(question, 5)
    if len(points) < 5:
        points.extend(knowledge.heuristic_points(question, 5 - len(points)))
    return dedupe_keep_order(points)[:5]


def _sentences(answer: str) -> List[str]:
    """把 Markdown 回答拆成可用于句子级溯源的短句/条目。"""
    text = answer or ""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    result: List[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or re.match(r"^[-*_]{3,}$", line):
            continue
        line = re.sub(r"^[>\-*+\d.、)）\s]+", "", line)
        if len(line) < 8:
            continue
        for piece in re.split(r"(?<=[。！？!?；;])\s*", line):
            piece = piece.strip()
            if len(piece) >= 8:
                result.append(piece)
    return result


def citation_stats(answer: str, n_sources: int) -> dict:
    """返回清洗后的回答、有效引用编号、句子级引用覆盖率。"""
    valid: List[int] = []
    invalid_count = 0

    def repl(match: re.Match) -> str:
        nonlocal invalid_count
        idx = int(match.group(1))
        if 1 <= idx <= n_sources:
            valid.append(idx)
            return f"[{idx}]"
        invalid_count += 1
        return ""

    cleaned = _CITE_RE.sub(repl, answer or "")
    sentences = _sentences(cleaned)
    cited_sentences = 0
    for sentence in sentences:
        indexes = [int(x) for x in _CITE_RE.findall(sentence)]
        if any(1 <= idx <= n_sources for idx in indexes):
            cited_sentences += 1
    coverage = cited_sentences / len(sentences) if sentences else 0.0
    return {
        "answer": cleaned,
        "validCitations": sorted(set(valid)),
        "invalidCount": invalid_count,
        "sentenceCount": len(sentences),
        "citedSentences": cited_sentences,
        "coverage": round(coverage, 4),
    }


def _range_label(confidence: float) -> str:
    if confidence >= 0.72:
        return "high"
    if confidence >= 0.45:
        return "medium"
    return "low"


def _confidence(hits: Sequence[Hit], coverage: float, refused: bool) -> tuple:
    if not hits:
        return (0.1, "low")
    max_vec = max((max(0.0, h.vector) for h in hits), default=0.0)
    max_bm25 = max((max(0.0, h.bm25) for h in hits), default=0.0)
    max_exact = max((max(0.0, h.exact) for h in hits), default=0.0)
    evidence = max(
        min(1.0, max_vec),
        min(1.0, max_bm25 / 12.0) * 0.85,
        min(1.0, max_exact) * 0.9,
    )
    conf = 0.60 * evidence + 0.40 * max(0.0, min(1.0, coverage))
    if refused:
        conf = min(conf, 0.25)
    conf = round(max(0.0, min(1.0, conf)), 2)
    return (conf, _range_label(conf))


def _refusal_text() -> str:
    return (
        "根据当前资料无法确定这个问题。检索到的课程资料中没有找到足以支撑回答的依据。"
        "建议补充更具体的关键词、换一种问法，或在资料库上传覆盖该知识点的课程资料。"
    )


def _credibility(rank: int, hit: Hit) -> str:
    if rank == 0:
        return "直接依据"
    if hit.exact >= 0.25 or hit.rerank >= 0.55 or rank <= 1:
        return "直接依据"
    return "相关参考"


def _source_item(rank: int, hit: Hit) -> SourceItem:
    doc = store.get_doc(hit.doc_id) or {}
    return SourceItem(
        doc_id=hit.doc_id,
        doc_name=hit.doc_name,
        page=hit.page,
        snippet=snippet(hit.text, 200),
        chunk_index=hit.chunk_index,
        evidence_level=_credibility(rank, hit),
        score=round(hit.score, 4),
        bm25=round(hit.bm25, 4),
        vector=round(hit.vector, 4),
        rrf=round(hit.rrf, 5),
        rerank=round(hit.rerank, 4),
        heading=hit.heading or None,
        content=hit.text,
        version=str(doc.get("version") or "1.0"),
    )


def _call_answer(
    req: DocQaRequest,
    model: str,
    hits: Sequence[Hit],
    history: Sequence[dict],
    analysis: Dict[str, Any],
    strict: bool = False,
) -> str:
    blocks = []
    for index, hit in enumerate(hits, start=1):
        location = f"{hit.doc_name}" + (f" 第{hit.page}页" if hit.page else "")
        if hit.heading:
            location += f"｜{hit.heading}"
        blocks.append(f"[{index}] 来源：{location}\n{hit.text}")

    system = prompts.RAG_SYSTEM
    if strict:
        system += (
            "\n【严格引用要求】上一次回答没有给出有效引用。这一次每个关键事实句末都必须标注 [1]、[2] 等，"
            "编号必须在 1~资料片段数之间；不得编造编号，不得只给参考文献列表。"
        )
    user_prompt = prompts.rag_user_prompt(
        req.question, blocks, _history_lines(history),
        str(analysis.get("rewrittenQuery") or ""), str(analysis.get("intent") or ""),
    )
    try:
        return llm.chat(
            [{"role": "system", "content": system}, {"role": "user", "content": user_prompt}],
            temperature=0.3 if not strict else 0.2,
            timeout=settings.llm_gen_timeout,
            max_tokens=2000,
            model=model,
            base_url=req.base_url,
            api_key=req.api_key,
        )
    except llm.LLMModelError as exc:
        raise BizError(exc.user_msg) from exc
    except llm.LLMError as exc:
        log.error("RAG 答案生成失败：%s", exc)
        raise BizError(MSG_AI_BUSY) from exc


def qa_docs(req: DocQaRequest) -> Dict[str, Any]:
    started = time.time()
    question = (req.question or "").strip()
    doc_ids = [int(d) for d in (req.doc_ids or [])]
    if not doc_ids or len(doc_ids) > 5 or not question or len(question) > 2000:
        raise BizError(MSG_PARAM_ERROR)
    if not models.is_valid_model(req.model):
        raise BizError(MSG_MODEL_FORMAT)
    model = models.resolve(req.model)
    top_k = req.top_k if req.top_k and req.top_k > 0 else settings.default_top_k
    top_k = min(int(top_k), settings.max_top_k)

    existing = [doc_id for doc_id in doc_ids if store.has_doc(doc_id)]
    if not existing:
        raise BizError(MSG_DOC_NOT_FOUND)
    if len(existing) != len(doc_ids):
        log.warning("P3 部分文档无索引，已忽略：请求=%s 命中=%s", doc_ids, existing)
    doc_ids = existing

    history = _history_items(req.history or [], question)
    analysis = analyze_query(
        question, history, doc_ids,
        model=model, base_url=req.base_url, api_key=req.api_key, use_llm=bool(req.use_rewrite),
    )
    queries = _queries_for(analysis, question)
    hits = store.search_many(
        doc_ids, queries, top_k, rrf_k=req.rrf_k, bm25_weight=req.bm25_weight,
        vector_weight=req.vector_weight, exact_weight=req.exact_weight,
        rerank=bool(req.use_rerank), include_zero=False,
    )
    sources = [_source_item(rank, hit) for rank, hit in enumerate(hits)]

    if not hits:
        _record_log(
            "qa", question, docs=doc_ids, hits=0, confidence=0.1, refused=True,
            model=model, costMs=round((time.time() - started) * 1000, 1), topK=top_k,
        )
        return DocQaData(
            answer=_refusal_text(),
            sources=[],
            knowledge_points=_qa_knowledge_points(analysis, question),
            model=model,
            confidence=0.1,
            confidence_label="low",
            refused=True,
            citation_coverage=0.0,
            query_analysis=analysis,
        ).model_dump(by_alias=True)

    # 第一轮生成
    raw_answer = _call_answer(req, model, hits, history, analysis, strict=False)
    refusal_detected = bool(_REFUSAL_RE.search(raw_answer or ""))

    stats = citation_stats(raw_answer, len(sources))
    if not refusal_detected and not stats["validCitations"]:
        # 引用约束校验失败：用更严格的提示重试一次
        log.info("RAG 回答未给出有效引用，触发严格引用重试 query=%r", question[:40])
        try:
            raw_answer = _call_answer(req, model, hits, history, analysis, strict=True)
        except BizError:
            raise
        refusal_detected = bool(_REFUSAL_RE.search(raw_answer or ""))
        stats = citation_stats(raw_answer, len(sources))

    # 只有“整段回答基本都在说资料不足”才判为拒答；模型在完整讲解中注明某个子问题
    # 资料未覆盖，不应被误判为拒答（例如给出部分结论后再说明某方面无法确定）。
    refused = bool(refusal_detected and (not stats["validCitations"] or stats["coverage"] < 0.35))
    if not stats["validCitations"] and not refused:
        # 仍无引用则回退为拒答，避免把无依据的回答当成有资料支撑
        log.warning("RAG 严格重试后仍无有效引用，回退拒答 query=%r", question[:40])
        refused = True
        raw_answer = _refusal_text()
        stats = citation_stats(raw_answer, len(sources))

    confidence, label = _confidence(hits, stats["coverage"], refused)
    if refused:
        confidence, label = min(confidence, 0.25), "low"
        # 拒答时不再声称给出来源作为答案依据，但保留已检索片段供用户排查
        answer = raw_answer if "根据当前资料" in raw_answer else _refusal_text()
    else:
        answer = stats["answer"].strip()

    points = _qa_knowledge_points(analysis, question)

    log.info(
        "RAG qa user=%s docs=%s topK=%d hits=%d confidence=%.2f refused=%s cost=%.1fs",
        req.user_id, doc_ids, top_k, len(hits), confidence, refused, time.time() - started,
    )
    _record_log(
        "qa", question, docs=doc_ids, hits=len(hits), confidence=confidence, refused=refused,
        model=model, costMs=round((time.time() - started) * 1000, 1), topK=top_k,
    )
    return DocQaData(
        answer=answer,
        sources=sources,
        knowledge_points=points,
        model=model,
        confidence=confidence,
        confidence_label=label,
        refused=refused,
        citation_coverage=stats["coverage"],
        query_analysis=analysis,
    ).model_dump(by_alias=True)


# --------------------------------------------------------------------------- 检索调试
def debug(req: RagDebugRequest) -> Dict[str, Any]:
    started = time.time()
    query = (req.query or "").strip()
    if not query or len(query) > 2000 or not req.doc_ids:
        raise BizError(MSG_PARAM_ERROR)
    if not models.is_valid_model(req.model):
        raise BizError(MSG_MODEL_FORMAT)
    existing = [int(d) for d in req.doc_ids if store.has_doc(int(d))]
    if not existing:
        raise BizError(MSG_DOC_NOT_FOUND)
    model = models.resolve(req.model)

    t0 = time.time()
    if req.use_rewrite:
        analysis = analyze_query(
            query, [], existing, model=model, base_url=req.base_url, api_key=req.api_key, use_llm=True
        )
    else:
        analysis = {
            "originalQuery": query, "rewrittenQuery": query, "intent": _fallback_intent(query),
            "keywords": knowledge.heuristic_points(query, 8),
            "knowledgePoints": knowledge.heuristic_points(query, 3),
            "course": "", "chapter": "", "matchedDocIds": [], "usedLlm": False,
        }
        course, chapter, ids = _match_doc_meta(query, query, _doc_catalog(existing)[0])
        analysis.update({"course": course, "chapter": chapter, "matchedDocIds": ids})
    t1 = time.time()
    queries = _queries_for(analysis, query)
    hits = store.search_many(
        existing, queries, req.top_k,
        rrf_k=req.rrf_k, bm25_weight=req.bm25_weight, vector_weight=req.vector_weight,
        exact_weight=req.exact_weight, rerank=req.use_rerank, include_zero=True,
        chunk_strategy=req.chunk_strategy, chunk_size=req.chunk_size, chunk_overlap=req.chunk_overlap,
    )
    t2 = time.time()
    results = [
        RagDebugHit(
            doc_id=hit.doc_id, doc_name=hit.doc_name, page=hit.page, chunk_index=hit.chunk_index,
            heading=hit.heading, snippet=snippet(hit.text, 180), content=hit.text,
            bm25=round(hit.bm25, 4), vector=round(hit.vector, 4), exact=round(hit.exact, 4),
            rrf=round(hit.rrf, 5), rerank=round(hit.rerank, 4), final_score=round(hit.score, 5),
            rank_bm25=hit.rank_bm25, rank_vector=hit.rank_vector, rank_exact=hit.rank_exact,
            rank_final=hit.rank_final,
        )
        for hit in hits
    ]
    config = {
        "topK": req.top_k, "useRewrite": req.use_rewrite, "useRerank": req.use_rerank,
        "rrfK": req.rrf_k, "bm25Weight": req.bm25_weight, "vectorWeight": req.vector_weight,
        "exactWeight": req.exact_weight, "chunkStrategy": req.chunk_strategy,
        "chunkSize": req.chunk_size, "chunkOverlap": req.chunk_overlap, "queries": queries,
    }
    log.info(
        "RAG debug docs=%s query=%r hits=%d rewrite=%s rerank=%s cost=%.2fs",
        existing, query[:40], len(results), req.use_rewrite, req.use_rerank, time.time() - started,
    )
    _record_log(
        "debug", query, docs=existing, hits=len(results), model=model,
        costMs=round((time.time() - started) * 1000, 1), rewrite=req.use_rewrite, rerank=req.use_rerank,
        chunkStrategy=req.chunk_strategy,
    )
    return RagDebugData(
        query=query,
        query_analysis=analysis,
        config=config,
        results=results,
        timings_ms={
            "queryMs": round((t1 - t0) * 1000, 1),
            "retrievalMs": round((t2 - t1) * 1000, 1),
            "totalMs": round((time.time() - started) * 1000, 1),
        },
    ).model_dump(by_alias=True)


def chunk_preview(req: ChunkPreviewRequest) -> Dict[str, Any]:
    if req.chunk_overlap >= req.chunk_size:
        raise BizError(MSG_PARAM_ERROR)
    data = store.preview_chunks(req.doc_id, req.strategy, req.chunk_size, req.chunk_overlap)
    if not data:
        raise BizError(MSG_DOC_NOT_FOUND)
    return data


def reindex(req: RagReindexRequest) -> Dict[str, Any]:
    if req.chunk_overlap >= req.chunk_size:
        raise BizError(MSG_PARAM_ERROR)
    data = store.rebuild(req.doc_id, req.strategy, req.chunk_size, req.chunk_overlap)
    if not data:
        raise BizError(MSG_DOC_NOT_FOUND)
    return data


def sync_meta(req: RagMetaRequest) -> Dict[str, Any]:
    """Java 侧维护课程/章节/版本等元数据后，同步给本地索引。"""
    if not store.get_doc(req.doc_id):
        return {"docId": req.doc_id, "synced": False}
    store.update_profile(
        req.doc_id, title=req.title, summary=req.summary,
        knowledge_points=req.knowledge_points, course=req.course,
        chapter=req.chapter, version=req.version,
    )
    return {"docId": req.doc_id, "synced": True}
