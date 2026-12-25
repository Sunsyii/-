"""P1~P9 的业务实现（路由层只负责收参数 + 包统一信封）。"""
from __future__ import annotations

import logging
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from . import knowledge, llm, models, parsing, prompts, rag
from .config import settings
from .result import (
    MSG_AI_BUSY,
    MSG_API_KEY_TOO_LONG,
    MSG_BASE_URL_INVALID,
    MSG_CONNECTION_FAILED,
    MSG_DOC_NOT_FOUND,
    MSG_DOC_PARSE_FAILED,
    MSG_GENERATE_FAILED,
    MSG_MODEL_FORMAT,
    MSG_PARAM_ERROR,
    BizError,
)
from .schemas import (
    AdviceData,
    ChatData,
    DocParseData,
    DocQaData,
    ExerciseData,
    ExerciseItem,
    ExtractKpData,
    HealthData,
    ModelInfo,
    ModelsData,
    PlanItem,
    SourceItem,
    SummaryData,
    TestModelData,
)
from .textutils import chunk_pages_structured, dedupe_keep_order, snippet, truncate
from .vectorstore import store

log = logging.getLogger("studymate.service")

MAX_QUESTION_CHARS = 2000
MAX_HISTORY = 20
MAX_DOC_CHARS_FOR_PROFILE = 8000
MAX_BASE_URL_CHARS = 255
MAX_API_KEY_CHARS = 512
_BASE_URL_RE = re.compile(r"^https?://[^\s]+$", re.IGNORECASE)


def _llm_conn(req) -> tuple:
    """取出请求里的「自有模型服务」配置并做基本校验；空值表示用 .env 的默认服务。"""
    base_url = str(getattr(req, "base_url", None) or "").strip()
    api_key = str(getattr(req, "api_key", None) or "").strip()
    if base_url and (len(base_url) > MAX_BASE_URL_CHARS or not _BASE_URL_RE.match(base_url)):
        raise BizError(MSG_BASE_URL_INVALID)
    if len(api_key) > MAX_API_KEY_CHARS:
        raise BizError(MSG_API_KEY_TOO_LONG)
    return (base_url or None), (api_key or None)


# =========================================================================== P1
def health() -> Dict[str, Any]:
    return HealthData(
        model=settings.llm_model,
        vector_db=settings.vector_db_name,
        llm_configured=settings.llm_ready,
    ).model_dump(by_alias=True)


def model_options() -> Dict[str, Any]:
    """提问界面下拉框用的可选模型清单（白名单与默认值都来自 .env）。"""
    return ModelsData(
        default_model=models.DEFAULT_MODEL,
        models=[
            ModelInfo(
                id=item["id"],
                label=item["label"],
                is_default=item["id"] == models.DEFAULT_MODEL,
            )
            for item in models.AVAILABLE
        ],
    ).model_dump(by_alias=True)


# =========================================================================== P2
def chat(req) -> Dict[str, Any]:
    messages = [m for m in (req.messages or []) if (m.content or "").strip()]
    if not messages:
        raise BizError(MSG_PARAM_ERROR)
    if messages[-1].role != "user":
        raise BizError(MSG_PARAM_ERROR)  # 契约：最后一条必为当前用户提问
    question = messages[-1].content.strip()
    if len(question) > MAX_QUESTION_CHARS:
        raise BizError(MSG_PARAM_ERROR)
    if not models.is_valid_model(req.model):
        raise BizError(MSG_MODEL_FORMAT)  # 模型名格式非法（空值 = 用默认模型）
    model = models.resolve(req.model)
    base_url, api_key = _llm_conn(req)

    payload = [{"role": "system", "content": prompts.CHAT_SYSTEM}]
    for message in messages[-MAX_HISTORY:]:
        role = message.role if message.role in ("user", "assistant") else "user"
        content = truncate(message.content.strip(), 4000)
        if content:
            payload.append({"role": role, "content": content})

    started = time.time()
    try:
        answer = llm.chat(
            payload,
            temperature=0.4,
            timeout=settings.llm_gen_timeout,
            max_tokens=2000,
            model=model,
            base_url=base_url,
            api_key=api_key,
        )
    except llm.LLMModelError as exc:
        log.error("P2 模型不可用：%s", exc)
        raise BizError(exc.user_msg) from exc
    except llm.LLMError as exc:
        log.error("P2 模型调用失败：%s", exc)
        raise BizError(MSG_AI_BUSY) from exc
    if not (answer or "").strip():
        raise BizError(MSG_GENERATE_FAILED)

    points = knowledge.extract_points(question, limit=5)
    log.info(
        "P2 user=%s session=%s model=%s 耗时=%.1fs 知识点=%s",
        req.user_id, req.session_id, model, time.time() - started, points,
    )
    return ChatData(
        answer=answer.strip(), knowledge_points=points, model=model
    ).model_dump(by_alias=True)


# =========================================================================== P3
def qa_docs(req) -> Dict[str, Any]:
    # 完整 RAG 链路（查询理解 → BM25/向量/精确匹配 → RRF → 可选重排 → 引用校验）
    # 实现在 app/rag.py，旧字段保持兼容。
    return rag.qa_docs(req)


# =========================================================================== P4
def parse_document(
    filename: str, data: bytes, doc_id: int, user_id: int,
    course: Optional[str] = None, chapter: Optional[str] = None, version: Optional[str] = None,
) -> Dict[str, Any]:
    started = time.time()
    try:
        title, pages = parsing.parse_document(filename, data)
    except parsing.ParseError as exc:
        log.warning("P4 解析失败 docId=%s file=%s：%s", doc_id, filename, exc.msg)
        raise BizError(exc.msg) from exc

    chunks = chunk_pages_structured(
        pages, size=settings.chunk_size, overlap=settings.chunk_overlap, strategy="structure"
    )
    if not chunks:
        raise BizError(MSG_DOC_PARSE_FAILED)

    file_type = Path(filename or "").suffix.lower().lstrip(".") or "unknown"
    try:
        store.save_doc(
            doc_id, filename, file_type, chunks, user_id=user_id, title=title,
            course=course, chapter=chapter, version=version, full_text="\n".join(text for _, text in pages),
        )
    except Exception as exc:  # 向量化/落盘异常 → 按契约记为解析失败
        log.exception("P4 向量化入库异常 docId=%s：%s", doc_id, exc)
        raise BizError(MSG_DOC_PARSE_FAILED) from exc

    full_text = "\n".join(text for _, text in pages)
    profile = knowledge.extract_doc_profile(full_text[:MAX_DOC_CHARS_FOR_PROFILE], filename)
    store.update_profile(
        doc_id, title=profile["title"], summary=truncate(profile["summary"], 300),
        knowledge_points=profile["knowledgePoints"],
    )

    log.info(
        "P4 成功 docId=%s file=%s 页=%d 块=%d 耗时=%.1fs",
        doc_id, filename, len(pages), len(chunks), time.time() - started,
    )
    return DocParseData(
        doc_id=doc_id,
        title=profile["title"],
        summary=truncate(profile["summary"], 300),
        knowledge_points=profile["knowledgePoints"],
        chunk_count=len(chunks),
    ).model_dump(by_alias=True)


# =========================================================================== P5
def delete_document(doc_id: Optional[int], user_id: Optional[int]) -> None:
    """幂等删除：docId 不存在也返回成功。"""
    if doc_id is None:
        raise BizError(MSG_PARAM_ERROR)
    removed = store.delete_doc(int(doc_id))
    log.info("P5 docId=%s user=%s 删除=%s", doc_id, user_id, "已删除" if removed else "无数据(幂等)")
    return None


# =========================================================================== P6
_DIFFICULTY_CN = {"easy": "简单", "medium": "中等", "hard": "困难"}


def exercise(req) -> Dict[str, Any]:
    count = int(req.count or 5)
    system = prompts.exercise_system(count, req.difficulty, req.question_type)
    prompt = f"知识点：{req.knowledge_point}\n数量：{count}\n难度：{_DIFFICULTY_CN[req.difficulty]}\n请按要求输出 JSON。"
    if getattr(req, "doc_ids", None):
        hits = store.search_many(req.doc_ids, [req.knowledge_point], 4, rerank=True, include_zero=False)
        if hits:
            blocks = "\n\n".join(
                f"[{i}] {snippet(hit.text, 480)}" for i, hit in enumerate(hits, start=1)
            )
            system += (
                "\n【资料约束】以下题目应优先依据用户课程资料片段命制，题面与答案不得与资料冲突；"
                "资料未覆盖的细节不要编造。"
            )
            prompt = (
                f"【课程资料片段】\n{blocks}\n\n"
                f"请围绕知识点「{req.knowledge_point}」出 {count} 道题，难度：{_DIFFICULTY_CN[req.difficulty]}。\n"
                "题干、答案和解析都要能在上述资料中找到依据；只输出题目 JSON。"
            )
    base_url, api_key = _llm_conn(req)

    data = _chat_json_or_fail(system, prompt, max_tokens=3000,
                              base_url=base_url, api_key=api_key)
    raw = data.get("exercises")
    if not isinstance(raw, list):
        raw = data.get("questions") if isinstance(data.get("questions"), list) else []
    exercises = _sanitize_exercises(raw, count, req.question_type)
    if not exercises:
        raise BizError(MSG_GENERATE_FAILED)
    return ExerciseData(exercises=exercises).model_dump(by_alias=True)


def _sanitize_exercises(raw: Sequence[Any], count: int, question_type: str) -> List[ExerciseItem]:
    result: List[ExerciseItem] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        question = str(item.get("question") or item.get("stem") or "").strip()
        if not question:
            continue
        options = item.get("options")
        if isinstance(options, list):
            options = [str(opt).strip() for opt in options if str(opt).strip()]
        else:
            options = None
        qtype = str(item.get("type") or "").strip().lower()
        if qtype not in ("choice", "short_answer"):
            qtype = "choice" if options and len(options) >= 2 else "short_answer"
        if qtype == "choice" and (not options or len(options) < 2):
            qtype, options = "short_answer", None  # 没有选项不硬造，降级成简答题
        if question_type == "short_answer":
            qtype, options = "short_answer", None
        elif question_type == "choice" and qtype == "short_answer" and options:
            qtype = "choice"
        result.append(
            ExerciseItem(
                no=len(result) + 1,
                type=qtype,  # type: ignore[arg-type]
                question=question,
                options=options if qtype == "choice" else None,
                answer=str(item.get("answer") or "").strip(),
                explanation=str(item.get("explanation") or item.get("analysis") or "").strip(),
            )
        )
        if len(result) >= count:
            break
    return result


# =========================================================================== P7
def summary(req) -> Dict[str, Any]:
    base_url, api_key = _llm_conn(req)
    system = prompts.SUMMARY_SYSTEM
    prompt = prompts.summary_user_prompt(req.knowledge_point)
    if getattr(req, "doc_ids", None):
        hits = store.search_many(req.doc_ids, [req.knowledge_point], 4, rerank=True, include_zero=False)
        if hits:
            blocks = "\n\n".join(
                f"[{i}] {snippet(hit.text, 500)}" for i, hit in enumerate(hits, start=1)
            )
            system += (
                "\n【资料约束】优先依据用户课程资料片段进行整理；资料没有覆盖的内容要明确说“资料未覆盖”，不要编造。"
            )
            prompt = (
                f"【课程资料片段】\n{blocks}\n\n"
                f"知识点：{req.knowledge_point}\n\n请基于资料片段生成结构化总结 JSON。"
            )
    data = _chat_json_or_fail(
        system,
        prompt,
        max_tokens=2500,
        base_url=base_url,
        api_key=api_key,
    )
    text = str(data.get("summary") or data.get("content") or "").strip()
    if not text:
        raise BizError(MSG_GENERATE_FAILED)
    key_points = knowledge.clean_points(
        data.get("keyPoints") or data.get("key_points") or data.get("points"), limit=8
    )
    return SummaryData(summary=text, key_points=key_points).model_dump(by_alias=True)


# =========================================================================== P8
def advice(req) -> Dict[str, Any]:
    weak_points = [p.strip() for p in (req.weak_points or []) if p and p.strip()]
    if not weak_points or len(weak_points) > 10:
        raise BizError(MSG_PARAM_ERROR)
    if any(len(p) > 50 for p in weak_points):
        raise BizError(MSG_PARAM_ERROR)
    weak_points = dedupe_keep_order(weak_points)
    base_url, api_key = _llm_conn(req)

    data = _chat_json_or_fail(
        prompts.ADVICE_SYSTEM,
        prompts.advice_user_prompt(weak_points),
        max_tokens=2500,
        base_url=base_url,
        api_key=api_key,
    )
    text = str(data.get("advice") or data.get("content") or "").strip()
    if not text:
        raise BizError(MSG_GENERATE_FAILED)

    plan = _sanitize_plan(data.get("plan"), weak_points)
    return AdviceData(advice=text, plan=plan).model_dump(by_alias=True)


def _sanitize_plan(raw: Any, weak_points: Sequence[str]) -> List[PlanItem]:
    plan: List[PlanItem] = []
    if isinstance(raw, list):
        for item in raw:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            if not title:
                continue
            try:
                days = int(item.get("estimatedDays") or item.get("estimated_days") or 2)
            except (TypeError, ValueError):
                days = 2
            plan.append(
                PlanItem(
                    step=len(plan) + 1,
                    title=truncate(title, 60),
                    detail=str(item.get("detail") or item.get("description") or "").strip(),
                    estimated_days=max(1, min(days, 14)),
                )
            )
            if len(plan) >= 6:
                break
    if not plan:  # 模型没给出计划时兜底，保证前端有内容可展示
        for point in list(weak_points)[:5]:
            plan.append(
                PlanItem(
                    step=len(plan) + 1,
                    title=f"{point}专题",
                    detail=f"复习《{point}》的基本概念与典型例题，完成 5 道相关练习并整理错题。",
                    estimated_days=2,
                )
            )
    return plan


# =========================================================================== P9
def extract_kp(req) -> Dict[str, Any]:
    texts = [t for t in (req.texts or []) if isinstance(t, str) and t.strip()]
    if not texts or len(texts) > 100:
        raise BizError(MSG_PARAM_ERROR)
    if any(len(t) > MAX_QUESTION_CHARS for t in texts):
        raise BizError(MSG_PARAM_ERROR)
    points = knowledge.extract_points_batch(texts, limit=50)
    if not points:
        # 兜底也没抽到时返回空数组，不当作错误（契约只要求合并去重）
        points = []
    return ExtractKpData(knowledge_points=points).model_dump(by_alias=True)


# =========================================================================== 公共
def _chat_json_or_fail(
    system: str,
    user: str,
    *,
    max_tokens: int,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """模型 JSON 调用：解析失败时补一次“只输出 JSON”的重试，仍失败抛契约文案。"""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    try:
        return llm.chat_json(
            messages,
            temperature=0.5,
            timeout=settings.llm_gen_timeout,
            max_tokens=max_tokens,
            base_url=base_url,
            api_key=api_key,
        )
    except llm.LLMError as exc:
        log.warning("模型首次返回不可用，重试一次：%s", exc)
    try:
        return llm.chat_json(
            messages + [{"role": "user", "content": "上次输出无法解析。请严格只输出 JSON，不要任何解释文字。"}],
            temperature=0.2,
            timeout=settings.llm_gen_timeout,
            max_tokens=max_tokens,
            base_url=base_url,
            api_key=api_key,
        )
    except llm.LLMError as exc:
        log.error("模型两次返回均不可用：%s", exc)
        raise BizError(MSG_GENERATE_FAILED) from exc


# =========================================================================== P11
def test_model(req) -> Dict[str, Any]:
    """用设置页填写的「模型 + 地址 + 密钥」发一次极短的请求，验证是否可用。"""
    if not models.is_valid_model(req.model):
        raise BizError(MSG_MODEL_FORMAT)
    model = models.resolve(req.model)
    base_url, api_key = _llm_conn(req)
    started = time.time()
    try:
        reply = llm.ping(model=model, base_url=base_url, api_key=api_key)
    except llm.LLMModelError as exc:
        log.warning("P11 模型不可用：%s", exc)
        raise BizError(exc.user_msg) from exc
    except llm.LLMError as exc:
        log.warning("P11 连接测试失败：%s", exc)
        raise BizError(MSG_CONNECTION_FAILED) from exc
    log.info("P11 连接测试通过 model=%s base=%s 耗时=%.1fs", model, base_url or settings.llm_base_url, time.time() - started)
    return TestModelData(
        ok=True,
        model=model,
        base_url=base_url or settings.llm_base_url,
        reply=(reply or "").strip()[:60],
    ).model_dump(by_alias=True)
