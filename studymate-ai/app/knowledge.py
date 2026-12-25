"""知识点抽取 / 文档画像。

- P2/P3：从用户提问里抽 0~5 个知识点（Java 落库供 E3 统计）；
- P4：抽文档摘要（≤300 字）+ 文档级知识点；
- P9：批量文本知识点抽取（合并去重 ≤50 个）。
模型不可用或返回异常时走关键词兜底，保证接口不因为“抽知识点”这一辅助能力失败。
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Iterable, List, Optional

from . import llm, prompts
from .config import settings
from .textutils import clean_text, dedupe_keep_order, first_line_title, truncate

log = logging.getLogger("studymate.kp")

MAX_POINT_CHARS = 50          # 契约：单个知识点 ≤50 字（Java 侧字段也是 50）
MAX_DOC_POINTS = 10           # 文档级知识点个数
MAX_BATCH_POINTS = 50         # P9 上限

_LATIN_TERM = re.compile(r"[A-Za-z][A-Za-z0-9_+#.\-]{1,19}")
_CJK_TERM = re.compile(r"[\u4e00-\u9fff]{2,12}")
_NOISE = re.compile(r"[\s\u3000]+")

# 兜底抽取时要滤掉的提问词 / 虚词
_STOP_TERMS = {
    "什么", "什么是", "为什么", "怎么", "怎样", "如何", "哪些", "哪个", "请问", "请", "问",
    "简述", "说明", "介绍", "解释", "分析", "比较", "区别", "联系", "作用", "意义", "原因",
    "我们", "你们", "他们", "可以", "能否", "是否", "一下", "一个", "这个", "那个", "这些", "那些",
    "以及", "并且", "但是", "因为", "所以", "如果", "关于", "对于", "进行", "需要", "应该",
}
_STOP_LATIN = {"the", "and", "for", "with", "that", "this", "what", "how", "why", "is", "are", "of", "to", "in", "on", "it"}
_TRAILING_PARTICLES = "的吗呢了吧呀啊么"


def clean_points(items: Optional[Iterable], limit: int) -> List[str]:
    """统一清洗模型返回的知识点：去空白/标点、限长、去重、截断。"""
    result: List[str] = []
    for item in items or []:
        if not isinstance(item, str):
            continue
        point = _NOISE.sub(" ", item).strip()
        point = point.strip("·、,，.;；:：-—_\"'“”()（）[]【】<>《》!！?？")
        if not point:
            continue
        if len(point) > MAX_POINT_CHARS:
            point = truncate(point, MAX_POINT_CHARS)
        if len(point) < 2 and point.isascii():
            continue
        result.append(point)
    return dedupe_keep_order(result)[:limit]


def heuristic_points(text: str, limit: int) -> List[str]:
    """不用模型的关键词兜底：英文术语 + 中文短语，按出现频次排序。"""
    if not text:
        return []
    text = clean_text(text)
    counter: Counter = Counter()
    order: dict = {}
    seq = 0

    for match in _LATIN_TERM.findall(text):
        term = match.strip(".-")
        if len(term) < 2 or term.lower() in _STOP_LATIN:
            continue
        counter[term] += 3 if term.isupper() and len(term) >= 2 else 1
        order.setdefault(term, seq)
        seq += 1

    for match in _CJK_TERM.findall(text):
        term = match
        for prefix in ("什么是", "什么叫", "如何", "怎样", "怎么", "为什么", "请问", "简述", "说明", "介绍", "解释"):
            if term.startswith(prefix) and len(term) > len(prefix) + 1:
                term = term[len(prefix):]
        while term and term[-1] in _TRAILING_PARTICLES:
            term = term[:-1]
        if len(term) < 2 or term in _STOP_TERMS:
            continue
        counter[term] += 1
        order.setdefault(term, seq)
        seq += 1

    ranked = sorted(counter.items(), key=lambda kv: (-kv[1], order.get(kv[0], 0), -len(kv[0])))
    return clean_points([term for term, _ in ranked], limit)


def extract_points(text: str, limit: int = 5) -> List[str]:
    """从一段文本（通常是最后一条用户提问）中抽知识点。"""
    text = (text or "").strip()
    if not text:
        return []
    try:
        data = llm.chat_json(
            [
                {"role": "system", "content": prompts.KP_SYSTEM},
                {"role": "user", "content": prompts.kp_user_prompt(truncate(text, 1500))},
            ],
            temperature=0.1,
            timeout=settings.llm_kp_timeout,
            max_tokens=400,
        )
        points = clean_points(data.get("knowledgePoints") or data.get("knowledge_points"), limit)
        if points:
            return points
        return []
    except Exception as exc:
        log.warning("模型抽取知识点失败，改用关键词兜底：%s", exc)
        return heuristic_points(text, limit)


def extract_points_batch(texts: List[str], limit: int = MAX_BATCH_POINTS) -> List[str]:
    """P9：一批文本合并去重抽知识点。"""
    texts = [t for t in (texts or []) if t and t.strip()]
    if not texts:
        return []
    joined = "\n".join(f"[{i}] {truncate(t, 500)}" for i, t in enumerate(texts, start=1))
    try:
        data = llm.chat_json(
            [
                {"role": "system", "content": prompts.KP_BATCH_SYSTEM},
                {"role": "user", "content": prompts.kp_user_prompt(truncate(joined, 8000))},
            ],
            temperature=0.1,
            timeout=settings.llm_kp_timeout,
            max_tokens=900,
        )
        points = clean_points(data.get("knowledgePoints") or data.get("knowledge_points"), limit)
        if points:
            return points
    except Exception as exc:
        log.warning("批量知识点抽取失败，改用关键词兜底：%s", exc)
    merged: List[str] = []
    for text in texts:
        merged.extend(heuristic_points(text, limit))
    return clean_points(merged, limit)


def extract_doc_profile(text: str, filename: str) -> dict:
    """P4：文档标题 / 摘要（≤300 字）/ 文档级知识点。模型失败时降级为文本截断。"""
    text = (text or "").strip()
    fallback_title = first_line_title(text, filename)
    fallback = {
        "title": fallback_title,
        "summary": truncate(_NOISE.sub(" ", text.replace("\n", " ")).strip(), 300) or f"《{fallback_title}》内容摘要生成失败。",
        "knowledgePoints": heuristic_points(text, MAX_DOC_POINTS),
    }
    if not text:
        return fallback
    try:
        data = llm.chat_json(
            [
                {"role": "system", "content": prompts.DOC_PROFILE_SYSTEM},
                {"role": "user", "content": prompts.doc_profile_prompt(truncate(text, 6000))},
            ],
            temperature=0.2,
            timeout=settings.llm_gen_timeout,
            max_tokens=900,
        )
    except Exception as exc:
        log.warning("文档画像模型调用失败，使用降级摘要：%s", exc)
        return fallback

    title = str(data.get("title") or "").strip() or fallback_title
    summary = _NOISE.sub(" ", str(data.get("summary") or "").replace("\n", " ")).strip()
    if not summary:
        summary = fallback["summary"]
    points = clean_points(data.get("knowledgePoints") or data.get("knowledge_points"), MAX_DOC_POINTS)
    return {"title": truncate(title, 60), "summary": truncate(summary, 300), "knowledgePoints": points}
