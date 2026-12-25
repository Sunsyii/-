"""文本处理：清洗、切块、分词、片段截取。

中文检索不依赖外部分词器：用「CJK 字符二元组 + 拉丁词 + 数字」作为 term，
召回效果稳定且零依赖（若安装了 jieba 则叠加一份词级 term，效果更好）。
"""
from __future__ import annotations

import re
from typing import Iterable, List, Optional, Sequence, Tuple

_CJK = "\u4e00-\u9fff\u3400-\u4dbf"
_CJK_RUN = re.compile(f"[{_CJK}]+")
_LATIN = re.compile(r"[A-Za-z][A-Za-z0-9_\-.]{1,}")
_NUMBER = re.compile(r"\d+(?:\.\d+)?")
_BLANK_LINES = re.compile(r"\n{3,}")
_SPACES = re.compile(r"[ \t\u00a0\u3000]+")
_SENT_END = re.compile(r"(?<=[。！？；!?;\.])\s*")

try:  # 可选依赖
    import jieba  # type: ignore

    jieba.setLogLevel(60)  # 关闭 jieba 的初始化日志
    _HAS_JIEBA = True
except Exception:  # pragma: no cover - 没装 jieba 也能跑
    _HAS_JIEBA = False


def clean_text(text: str) -> str:
    """统一空白、去掉过多空行，保留段落结构。"""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _SPACES.sub(" ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = _BLANK_LINES.sub("\n\n", text)
    return text.strip()


def tokenize(text: str) -> List[str]:
    """切词：拉丁词 + 数字 + CJK 二元组（+ jieba 词，若可用）。"""
    if not text:
        return []
    tokens: List[str] = []
    tokens.extend(m.lower() for m in _LATIN.findall(text))
    tokens.extend(_NUMBER.findall(text))
    for run in _CJK_RUN.findall(text):
        if len(run) == 1:
            tokens.append(run)
        else:
            tokens.extend(run[i:i + 2] for i in range(len(run) - 1))
    if _HAS_JIEBA:
        for word in jieba.cut(text):
            word = word.strip()
            if len(word) >= 2 and not word.isspace():
                tokens.append(word.lower())
    return tokens


def split_paragraphs(text: str) -> List[str]:
    parts = re.split(r"\n\s*\n+", text or "")
    result: List[str] = []
    for part in parts:
        for line in part.split("\n"):
            line = line.strip()
            if line:
                result.append(line)
    return result


def _split_long_paragraph(paragraph: str, size: int) -> List[str]:
    """超长段落按句末标点二次切分，保证单片不超过 size。"""
    if len(paragraph) <= size:
        return [paragraph]
    pieces: List[str] = []
    buf = ""
    for sentence in _SENT_END.split(paragraph):
        if not sentence:
            continue
        if len(buf) + len(sentence) <= size:
            buf += sentence
        else:
            if buf:
                pieces.append(buf.strip())
            while len(sentence) > size:  # 极端情况：单句仍然超长，硬切
                pieces.append(sentence[:size])
                sentence = sentence[size:]
            buf = sentence
    if buf.strip():
        pieces.append(buf.strip())
    return [p for p in pieces if p]


def chunk_text(text: str, size: int = 700, overlap: int = 120) -> List[str]:
    """按段落聚合切块，块间保留 overlap 个字符的重叠，避免语义被切断。"""
    paragraphs = split_paragraphs(clean_text(text))
    if not paragraphs:
        return []
    chunks: List[str] = []
    buf = ""
    for paragraph in paragraphs:
        for piece in _split_long_paragraph(paragraph, size):
            if not buf:
                buf = piece
            elif len(buf) + 1 + len(piece) <= size:
                buf = f"{buf}\n{piece}"
            else:
                chunks.append(buf)
                tail = buf[-overlap:] if overlap > 0 else ""
                buf = f"{tail}\n{piece}" if tail else piece
    if buf.strip():
        chunks.append(buf)
    # 去掉纯重复（重叠造成的极端情况）
    deduped: List[str] = []
    for chunk in chunks:
        chunk = chunk.strip()
        if chunk and (not deduped or chunk != deduped[-1]):
            deduped.append(chunk)
    return deduped


def chunk_pages(
    pages: Sequence[Tuple[Optional[int], str]],
    size: int = 700,
    overlap: int = 120,
) -> List[dict]:
    """把 (页码, 文本) 列表切成 [{page, text}]，页码随块保留（Word 为 None）。"""
    chunks: List[dict] = []
    for page, text in pages:
        for piece in chunk_text(text, size=size, overlap=overlap):
            chunks.append({"page": page, "text": piece})
    return chunks


_MD_HEADING = re.compile(r"^(#{1,6})\s+\S.*$")
_CN_CHAPTER = re.compile(r"^第[一二三四五六七八九十百零〇\d]+[章节讲篇单元](?:\s+.*)?$")
_CN_NUM_HEADING = re.compile(r"^[一二三四五六七八九十百]+\s*[、.．]\s*\S.{0,36}$")
_NUM_PUNCT_HEADING = re.compile(r"^\d+(?:\.\d+){0,3}\s*[、.．]\s*\S.{0,44}$")
_NUM_SPACE_HEADING = re.compile(r"^\d+(?:\.\d+){1,3}\s+\S.{0,44}$")
_EN_HEADING = re.compile(r"^(?:Chapter|Section|Part)\s+\d+.*$", re.IGNORECASE)


def _heading_level(line: str) -> Optional[int]:
    """识别常见章节标题；普通正文/列表项不做标题处理。"""
    text = (line or "").strip()
    if not text or len(text) > 72:
        return None
    match = _MD_HEADING.match(text)
    if match:
        return len(match.group(1))
    if _CN_CHAPTER.match(text):
        if "章" in text or "篇" in text or "部分" in text:
            return 1
        return 2
    if _CN_NUM_HEADING.match(text):
        return 2
    if _NUM_PUNCT_HEADING.match(text):
        number = re.match(r"^\d+(?:\.\d+)*", text)
        parts = number.group(0).split(".") if number else ["1"]
        # “1. 标题”是一级，1.1 是二级，依次下推
        if "." in text[: len(number.group(0)) + 1] and not re.match(r"^\d+[、.．]\s", text):
            return min(4, len(parts) + 1)
        return 1
    if _NUM_SPACE_HEADING.match(text):
        number = re.match(r"^\d+(?:\.\d+)*", text)
        return min(4, len(number.group(0).split("."))) if number else 2
    if _EN_HEADING.match(text):
        return 1
    return None


def looks_like_heading(line: str) -> bool:
    return _heading_level(line) is not None


def _units_with_heading(text: str) -> List[dict]:
    """把一页文本拆成带标题路径的段落单元。"""
    lines = (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    stack: List[tuple] = []
    units: List[dict] = []
    buf: List[str] = []
    current_path = ""

    def flush() -> None:
        nonlocal buf
        if buf:
            units.append({"text": "\n".join(buf).strip(), "heading": current_path})
            buf = []

    for raw in lines:
        line = raw.strip()
        if not line:
            flush()
            continue
        level = _heading_level(line)
        if level is not None:
            flush()
            while stack and stack[-1][0] >= level:
                stack.pop()
            heading_title = re.sub(r"^#{1,6}\s+", "", line).strip()
            stack.append((level, heading_title))
            current_path = " > ".join(item[1] for item in stack)
            continue
        buf.append(line)
    flush()
    return units


def _fixed_chunks(text: str, size: int, overlap: int) -> List[str]:
    text = clean_text(text)
    if not text:
        return []
    step = max(1, size - max(0, overlap))
    return [text[i:i + size] for i in range(0, len(text), step) if text[i:i + size].strip()]


def _structured_page_chunks(text: str, size: int, overlap: int) -> List[dict]:
    units = _units_with_heading(text)
    if not units:
        return []
    raw: List[dict] = []
    buf: List[str] = []
    buf_heading = ""
    buf_len = 0

    def emit() -> None:
        nonlocal buf, buf_len
        if not buf:
            return
        body = "\n".join(buf).strip()
        prefix = f"【{buf_heading}】\n" if buf_heading else ""
        raw.append({"text": (prefix + body).strip(), "heading": buf_heading})
        buf = []
        buf_len = 0

    for unit in units:
        heading = unit.get("heading") or ""
        if buf and heading != buf_heading:
            emit()
        buf_heading = heading
        for piece in _split_long_paragraph(unit["text"], size):
            if buf and buf_len + 1 + len(piece) > size:
                emit()
                buf_heading = heading
            buf.append(piece)
            buf_len += len(piece) + (1 if len(buf) > 1 else 0)
    emit()

    if overlap <= 0 or len(raw) <= 1:
        return raw
    result: List[dict] = []
    previous = ""
    for item in raw:
        prefix = ""
        if previous:
            tail = previous[-overlap:]
            # 不把上一条的标题前缀当成正文重叠，避免重复放大
            if tail.lstrip().startswith("【"):
                tail = ""
            if tail:
                prefix = tail + "\n"
        result.append({"text": (prefix + item["text"]).strip(), "heading": item["heading"]})
        previous = item["text"]
    return result


def chunk_pages_structured(
    pages: Sequence[Tuple[Optional[int], str]],
    size: int = 700,
    overlap: int = 120,
    strategy: str = "structure",
) -> List[dict]:
    """分块：stored 之外的三种策略均可按需重建，返回带标题路径与页码的块。

    - structure：结构感知，按标题路径聚合段落，尽量不跨章节；
    - paragraph：原有段落聚合 + 句末回退；
    - fixed：严格按字符窗口切分（用于调试台对照）。
    """
    size = max(120, int(size or 700))
    overlap = max(0, min(int(overlap or 0), size - 1))
    strategy = (strategy or "structure").lower()
    chunks: List[dict] = []
    for page, text in pages:
        if not text or not text.strip():
            continue
        if strategy == "fixed":
            pieces = _fixed_chunks(text, size, overlap)
            for piece in pieces:
                chunks.append({"page": page, "text": piece, "heading": ""})
        elif strategy == "paragraph":
            for piece in chunk_text(text, size=size, overlap=overlap):
                chunks.append({"page": page, "text": piece, "heading": ""})
        else:
            for piece in _structured_page_chunks(text, size, overlap):
                chunks.append({"page": page, "text": piece["text"], "heading": piece["heading"]})
    return [{"i": idx, **chunk} for idx, chunk in enumerate(chunks)]


def snippet(text: str, limit: int = 200) -> str:
    """来源片段：压平换行并截断到 limit 字。"""
    flat = _SPACES.sub(" ", (text or "").replace("\n", " ")).strip()
    return flat if len(flat) <= limit else flat[:limit] + "…"


def truncate(text: str, limit: int) -> str:
    text = text or ""
    return text if len(text) <= limit else text[:limit]


def first_line_title(text: str, fallback: str) -> str:
    """标题：优先第一行（2~60 字且不像正文句子），否则用文件名。"""
    for line in (text or "").split("\n"):
        line = line.strip()
        if 2 <= len(line) <= 60 and not line.endswith(("。", "，", "；", "：", ".", ",")):
            return line
    return fallback


def dedupe_keep_order(items: Iterable[str]) -> List[str]:
    seen = set()
    result: List[str] = []
    for item in items:
        key = (item or "").strip()
        if key and key not in seen:
            seen.add(key)
            result.append(key)
    return result
