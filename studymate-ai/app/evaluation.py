"""RAG 评测与消融实验。

- 检索指标：Recall@5 / Recall@10 / MRR@10 / nDCG@10；
- 问答指标：关键词覆盖率（答案准确率代理）、引用准确率、句子级引用支持率、拒答准确率、
  答案忠实度近似值、P95 延迟；
- 一次请求可运行多个实验配置，用于消融实验（BM25-only / 向量-only / 混合 / +重排）。
"""
from __future__ import annotations

import logging
import math
import re
import statistics
import time
from typing import Any, Dict, List, Optional, Sequence

from . import knowledge, models, rag
from .result import MSG_DOC_NOT_FOUND, MSG_MODEL_FORMAT, MSG_PARAM_ERROR, BizError
from .schemas import EvalExperiment, EvalSample, RagEvalRequest, ToolEvalRequest
from .textutils import tokenize, truncate
from .vectorstore import store as vector_store

log = logging.getLogger("studymate.eval")

_CITE_RE = re.compile(r"\[(\d{1,3})\]")


def _normalize(text: str) -> str:
    return re.sub(r"\s+", "", (text or "").lower())


def _keywords_of(sample: EvalSample) -> List[str]:
    keywords = [str(k).strip() for k in (sample.expected_keywords or []) if str(k).strip()]
    if not keywords and sample.expected_answer:
        keywords = knowledge.heuristic_points(sample.expected_answer, 5)
    return keywords


def _relevant(hit, sample: EvalSample, keywords: Sequence[str]) -> bool:
    if sample.expected_doc_id and int(hit.doc_id) != int(sample.expected_doc_id):
        return False
    if keywords:
        text = _normalize(hit.text)
        return any(_normalize(k) in text for k in keywords)
    return bool(sample.expected_doc_id)


def _retrieval_metrics(samples: Sequence[EvalSample], results: Sequence[List[Any]]) -> dict:
    recalls5: List[float] = []
    recalls10: List[float] = []
    mrrs: List[float] = []
    ndcgs: List[float] = []
    details: List[dict] = []
    for sample, hits in zip(samples, results):
        keywords = _keywords_of(sample)
        has_ground_truth = bool(sample.expected_doc_id or keywords)
        if not sample.answerable or not has_ground_truth:
            details.append({"question": sample.question, "evaluated": False})
            continue
        rank: Optional[int] = None
        for idx, hit in enumerate(hits[:10], start=1):
            if _relevant(hit, sample, keywords):
                rank = idx
                break
        recalls5.append(1.0 if rank and rank <= 5 else 0.0)
        recalls10.append(1.0 if rank and rank <= 10 else 0.0)
        mrrs.append(1.0 / rank if rank else 0.0)
        ndcgs.append((1.0 / math.log2(rank + 1)) if rank and rank <= 10 else 0.0)
        details.append({
            "question": sample.question,
            "evaluated": True,
            "expectedDocId": sample.expected_doc_id,
            "expectedKeywords": keywords,
            "firstRelevantRank": rank,
            "retrievedDocIds": [h.doc_id for h in hits[:10]],
            "retrievedChunks": [
                {"docId": h.doc_id, "chunkIndex": h.chunk_index, "snippet": h.text[:120]} for h in hits[:10]
            ],
        })

    def mean(values: List[float]) -> float:
        return round(sum(values) / len(values), 4) if values else 0.0

    return {
        "evaluatedCount": len([d for d in details if d.get("evaluated")]),
        "totalCount": len(samples),
        "recallAt5": mean(recalls5),
        "recallAt10": mean(recalls10),
        "mrrAt10": mean(mrrs),
        "ndcgAt10": mean(ndcgs),
        "details": details,
    }


def _support_rate(sentence: str, source_text: str) -> float:
    clean = _CITE_RE.sub("", sentence or "")
    s_tokens = {t for t in tokenize(clean) if len(t) >= 2}
    c_tokens = {t for t in tokenize(source_text or "") if len(t) >= 2}
    if not s_tokens:
        return 0.0
    return len(s_tokens & c_tokens) / len(s_tokens)


def _qa_metric_one(sample: EvalSample, result: Dict[str, Any]) -> Dict[str, Any]:
    answer = str(result.get("answer") or "")
    refused = bool(result.get("refused"))
    sources = result.get("sources") or []
    keywords = _keywords_of(sample)
    answer_norm = _normalize(answer)
    keyword_hits = [k for k in keywords if _normalize(k) in answer_norm]
    keyword_coverage = (len(keyword_hits) / len(keywords)) if keywords else (0.0 if refused else 1.0)

    citations = [int(x) for x in _CITE_RE.findall(answer)]
    valid_citations = [idx for idx in citations if 1 <= idx <= len(sources)]
    if sample.expected_doc_id:
        correct = sum(
            1 for idx in valid_citations
            if idx - 1 < len(sources) and int(sources[idx - 1].get("docId") or 0) == int(sample.expected_doc_id)
        )
    else:
        correct = len(valid_citations)
    citation_precision = (correct / len(citations)) if citations else 0.0

    support_scores: List[float] = []
    for sentence in rag._sentences(answer):
        cited = [int(x) for x in _CITE_RE.findall(sentence)]
        cited = [idx for idx in cited if 1 <= idx <= len(sources)]
        if not cited:
            continue
        source_text = "\n".join(str(sources[idx - 1].get("content") or "") for idx in cited)
        support_scores.append(_support_rate(sentence, source_text))
    sentence_support = (
        sum(1 for score in support_scores if score >= 0.18) / len(support_scores)
        if support_scores else 0.0
    )
    refusal_correct = 1.0 if refused == (not sample.answerable) else 0.0
    return {
        "question": sample.question,
        "answerable": sample.answerable,
        "refused": refused,
        "refusalCorrect": refusal_correct,
        "answer": truncate(answer, 900),
        "confidence": result.get("confidence"),
        "keywordCoverage": round(keyword_coverage, 4),
        "keywordHits": keyword_hits,
        "expectedKeywords": keywords,
        "citationPrecision": round(citation_precision, 4),
        "sentenceSupportRate": round(sentence_support, 4),
        "sentenceCount": len(support_scores),
        "latencyMs": round(float(result.get("_latency_ms") or 0), 1),
    }


def evaluate(req: RagEvalRequest) -> Dict[str, Any]:
    started = time.time()
    if not req.doc_ids or not req.samples or len(req.samples) > 50 or len(req.samples) == 0:
        raise BizError(MSG_PARAM_ERROR)
    if not models.is_valid_model(req.model):
        raise BizError(MSG_MODEL_FORMAT)
    existing = [int(d) for d in req.doc_ids if vector_store.has_doc(int(d))]
    if not existing:
        raise BizError(MSG_DOC_NOT_FOUND)
    experiments = list(req.experiments or [])
    if not experiments:
        experiments = [EvalExperiment(name="默认配置")]
    if len(experiments) > 8:
        experiments = experiments[:8]
    qa_count = len([s for s in req.samples if s.answerable]) + sum(1 for s in req.samples if not s.answerable)
    # 一次完整 RAG 问答通常 20~50 秒，受 Java/Feign 读超时限制，单次最多评测 6 条
    max_qa_samples = 6
    if any(exp.use_qa for exp in experiments) and qa_count > max_qa_samples:
        # 问答评测会真实调用大模型，限制单次耗时；检索消融实验不受此限制
        req.samples = req.samples[:max_qa_samples]

    analysis_cache: Dict[tuple, dict] = {}
    out_experiments: List[dict] = []
    for exp in experiments:
        exp_started = time.time()
        queries_per_sample: List[List[str]] = []
        all_hits: List[List[Any]] = []
        for sample in req.samples:
            key = (sample.question, bool(exp.use_rewrite))
            if key not in analysis_cache:
                # 用样例的期望文档作为可选目录；实际检索仍在所有已选资料范围内
                analysis_cache[key] = rag.analyze_query(
                    sample.question, [], existing,
                    model=req.model, base_url=req.base_url, api_key=req.api_key,
                    use_llm=bool(exp.use_rewrite),
                )
            analysis = analysis_cache[key]
            queries = rag._queries_for(analysis, sample.question)
            queries_per_sample.append(queries)
            hits = vector_store.search_many(
                existing, queries, max(10, req.top_k), rrf_k=60,
                bm25_weight=exp.bm25_weight, vector_weight=exp.vector_weight,
                exact_weight=exp.exact_weight, rerank=bool(exp.use_rerank), include_zero=False,
            )
            all_hits.append(hits)

        retrieval = _retrieval_metrics(req.samples, all_hits)
        result: Dict[str, Any] = {
            "name": exp.name,
            "config": {
                "useRewrite": exp.use_rewrite, "useRerank": exp.use_rerank,
                "bm25Weight": exp.bm25_weight, "vectorWeight": exp.vector_weight,
                "exactWeight": exp.exact_weight, "useQa": exp.use_qa, "topK": req.top_k,
            },
            "retrieval": {k: v for k, v in retrieval.items() if k != "details"},
            "retrievalDetails": retrieval["details"],
            "qa": None,
            "costMs": 0,
        }

        if exp.use_qa:
            qa_details: List[dict] = []
            for sample in req.samples:
                sample_started = time.time()
                try:
                    data = rag.qa_docs(rag.DocQaRequest(
                        user_id=0, doc_ids=existing, question=sample.question,
                        top_k=min(5, req.top_k), use_rewrite=exp.use_rewrite, use_rerank=exp.use_rerank,
                        rrf_k=60, bm25_weight=exp.bm25_weight, vector_weight=exp.vector_weight,
                        exact_weight=exp.exact_weight, model=req.model, base_url=req.base_url, api_key=req.api_key,
                    ))
                    data["_latency_ms"] = (time.time() - sample_started) * 1000
                    metric = _qa_metric_one(sample, data)
                except Exception as exc:  # 单条失败不拖垮整次评测
                    log.warning("问答评测样例失败：%s", exc)
                    metric = {
                        "question": sample.question, "answerable": sample.answerable,
                        "refused": False, "refusalCorrect": 0.0, "answer": "",
                        "error": str(exc)[:200], "keywordCoverage": 0.0, "citationPrecision": 0.0,
                        "sentenceSupportRate": 0.0, "latencyMs": round((time.time() - sample_started) * 1000, 1),
                    }
                qa_details.append(metric)

            def mean_of(key: str, answerable_only: bool = False) -> float:
                rows = [d for d in qa_details if d.get("error") is None and (d.get("answerable") or not answerable_only)]
                if not rows:
                    rows = [d for d in qa_details if d.get("error") is None]
                return round(sum(float(d.get(key) or 0.0) for d in rows) / len(rows), 4) if rows else 0.0

            latencies = sorted(float(d.get("latencyMs") or 0) for d in qa_details)
            p95 = latencies[min(len(latencies) - 1, math.ceil(0.95 * len(latencies)) - 1)] if latencies else 0.0
            result["qa"] = {
                "evaluatedCount": len(qa_details),
                "answerAccuracy": mean_of("keywordCoverage", answerable_only=True),
                "citationPrecision": mean_of("citationPrecision", answerable_only=True),
                "sentenceSupportRate": mean_of("sentenceSupportRate", answerable_only=True),
                "faithfulness": mean_of("sentenceSupportRate", answerable_only=True),
                "refusalAccuracy": mean_of("refusalCorrect"),
                "avgLatencyMs": round(statistics.mean(latencies), 1) if latencies else 0.0,
                "p95LatencyMs": round(p95, 1),
                "details": qa_details,
            }

        result["costMs"] = round((time.time() - exp_started) * 1000, 1)
        out_experiments.append(result)
        log.info("eval experiment=%s samples=%d qa=%s cost=%.1fs", exp.name, len(req.samples), exp.use_qa, (time.time() - exp_started))

    return {
        "sampleCount": len(req.samples),
        "docIds": existing,
        "experimentCount": len(out_experiments),
        "experiments": out_experiments,
        "totalCostMs": round((time.time() - started) * 1000, 1),
    }


def evaluate_tools(req: ToolEvalRequest) -> Dict[str, Any]:
    """学习工具轻量抽检：检查出题/总结/建议的结构合规性与关键信息覆盖。

    这里不把“结构合规”冒充成“教学质量”，而是作为可复现的自动预检指标，
    论文中可与人工评分结合使用。
    """
    from . import services
    from .schemas import ExerciseRequest, SummaryRequest, AdviceRequest

    started = time.time()
    point = (req.knowledge_point or "").strip()
    if not point:
        raise BizError(MSG_PARAM_ERROR)
    weak = [str(x).strip() for x in (req.weak_points or []) if str(x).strip()][:3] or [point]
    common = dict(model=req.model, base_url=req.base_url, api_key=req.api_key)

    ex_data = services.exercise(ExerciseRequest(
        knowledge_point=point, count=3, difficulty="medium", question_type="mixed", **common,
    ))
    exercises = ex_data.get("exercises") or []
    keywords = knowledge.heuristic_points(point, 5)
    valid_exercises = 0
    choice_count = 0
    short_count = 0
    keyword_coverages: List[float] = []
    for item in exercises:
        qtype = item.get("type")
        options = item.get("options") or []
        ok = bool(str(item.get("question") or "").strip() and str(item.get("answer") or "").strip()
                  and str(item.get("explanation") or "").strip())
        if qtype == "choice":
            choice_count += 1
            ok = ok and len(options) == 4
        else:
            short_count += 1
        if ok:
            valid_exercises += 1
        hay = _normalize(" ".join(str(item.get(k) or "") for k in ("question", "answer", "explanation")))
        if keywords:
            keyword_coverages.append(sum(1 for k in keywords if _normalize(k) in hay) / len(keywords))
    exercise_total = len(exercises)
    exercise_structural = (valid_exercises / exercise_total) if exercise_total else 0.0
    exercise_keyword = sum(keyword_coverages) / len(keyword_coverages) if keyword_coverages else 0.0

    summary_data = services.summary(SummaryRequest(knowledge_point=point, **common))
    summary_text = str(summary_data.get("summary") or "")
    key_points = summary_data.get("keyPoints") or []
    summary_ok = len(summary_text) >= 200 and len(key_points) >= 3

    advice_data = services.advice(AdviceRequest(weak_points=weak, **common))
    plan = advice_data.get("plan") or []
    plan_ok = 3 <= len(plan) <= 6 and all(
        str(item.get("title") or "").strip() and str(item.get("detail") or "").strip()
        and 1 <= int(item.get("estimatedDays") or 0) <= 14 for item in plan
    )
    total_days = sum(int(item.get("estimatedDays") or 0) for item in plan)
    advice_text = str(advice_data.get("advice") or "")

    return {
        "knowledgePoint": point,
        "exercise": {
            "total": exercise_total,
            "choiceCount": choice_count,
            "shortAnswerCount": short_count,
            "validCount": valid_exercises,
            "structuralCompliance": round(exercise_structural, 4),
            "keywordCoverage": round(exercise_keyword, 4),
            "passed": bool(exercise_total >= 1 and exercise_structural >= 0.99),
        },
        "summary": {
            "charCount": len(summary_text),
            "keyPointCount": len(key_points),
            "hasStructure": bool("###" in summary_text or "##" in summary_text or "\n-" in summary_text),
            "passed": bool(summary_ok),
        },
        "advice": {
            "textCharCount": len(advice_text),
            "planCount": len(plan),
            "totalDays": total_days,
            "passed": bool(advice_text.strip() and plan_ok),
        },
        "costMs": round((time.time() - started) * 1000, 1),
    }
