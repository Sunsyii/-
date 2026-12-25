"""文档解析：PDF / DOCX / DOC → (标题, [(页码, 文本)])。

- PDF：pypdf 逐页抽文本，页码原样保留（契约里 P3 的 page）；
- DOCX：python-docx 抽段落 + 表格，Word 没有可靠页码，page 统一为 None；
- DOC：优先用 LibreOffice 转成 docx 再解析；找不到 LibreOffice 就按契约返回标准失败文案。
"""
from __future__ import annotations

import io
import logging
import os
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

from .result import (
    MSG_DOC_ENCRYPTED,
    MSG_DOC_FORMAT_UNSUPPORTED,
    MSG_DOC_PARSE_FAILED,
    MSG_SCANNED_PDF,
)
from .textutils import clean_text, first_line_title

log = logging.getLogger("studymate.parse")

SUPPORTED_EXT = {".pdf", ".doc", ".docx"}
MIN_TEXT_CHARS = 40
# 页面数量上限，防止超大文件把向量库写爆（20MB 的正常教材远小于此）
MAX_PAGES = 2000


class ParseError(Exception):
    """解析失败，msg 可直接返回给前端展示。"""

    def __init__(self, msg: str):
        super().__init__(msg)
        self.msg = msg


def find_soffice() -> Optional[str]:
    """定位本机 LibreOffice（用于解析 .doc），找不到返回 None。"""
    env_path = os.getenv("SOFFICE_PATH")
    if env_path and Path(env_path).exists():
        return env_path
    found = shutil.which("soffice") or shutil.which("soffice.exe")
    if found:
        return found
    candidates = [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    return None


def parse_document(filename: str, data: bytes) -> Tuple[str, List[Tuple[Optional[int], str]]]:
    """解析上传文件，返回 (标题, [(页码, 文本)])；失败抛 ParseError。"""
    if not data:
        raise ParseError(MSG_DOC_PARSE_FAILED)
    ext = Path(filename or "").suffix.lower()
    stem = Path(filename or "").stem or "未命名文档"
    if ext not in SUPPORTED_EXT:
        log.warning("不支持的文件类型：%s", filename)
        raise ParseError(MSG_DOC_FORMAT_UNSUPPORTED)

    if ext == ".pdf":
        pages = _parse_pdf(data)
    elif ext == ".docx":
        pages = _parse_docx(data)
    else:
        pages = _parse_doc(data, stem)

    pages = [(page, text) for page, text in pages if text and text.strip()]
    if not pages:
        raise ParseError(MSG_SCANNED_PDF if ext == ".pdf" else MSG_DOC_PARSE_FAILED)

    total_chars = sum(len(text) for _, text in pages)
    if total_chars < MIN_TEXT_CHARS:
        # PDF 多半是扫描版（图片），Word 则多半是空文档
        raise ParseError(MSG_SCANNED_PDF if ext == ".pdf" else MSG_DOC_PARSE_FAILED)

    title = first_line_title(pages[0][1], stem)
    return title, pages


# --------------------------------------------------------------------------- PDF
def _parse_pdf(data: bytes) -> List[Tuple[Optional[int], str]]:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
        if getattr(reader, "is_encrypted", False):
            try:
                reader.decrypt("")
            except Exception as exc:  # 有密码，无法解析
                log.warning("PDF 已加密：%s", exc)
                raise ParseError(MSG_DOC_ENCRYPTED) from exc
        pages: List[Tuple[Optional[int], str]] = []
        for index, page in enumerate(reader.pages[:MAX_PAGES], start=1):
            try:
                text = page.extract_text() or ""
            except Exception as exc:  # 个别页提取失败不影响整篇
                log.warning("PDF 第 %d 页解析失败：%s", index, exc)
                text = ""
            text = clean_text(text)
            if text:
                pages.append((index, text))
        return pages
    except ParseError:
        raise
    except Exception as exc:
        log.warning("PDF 解析异常：%s", exc)
        raise ParseError(MSG_DOC_PARSE_FAILED) from exc


# -------------------------------------------------------------------------- DOCX
def _parse_docx(data: bytes) -> List[Tuple[Optional[int], str]]:
    import docx  # python-docx

    try:
        document = docx.Document(io.BytesIO(data))
        parts: List[str] = []
        for paragraph in document.paragraphs:
            text = paragraph.text.strip() if paragraph.text else ""
            if not text:
                continue
            style_name = ""
            try:
                style_name = (paragraph.style.name or "") if paragraph.style else ""
            except Exception:
                style_name = ""
            # 保留 Word 标题层级，后续结构感知分块可据此生成标题路径
            if style_name.lower().startswith("heading") or style_name.startswith("标题"):
                digits = "".join(ch for ch in style_name if ch.isdigit())
                level = int(digits) if digits else 1
                level = max(1, min(level, 6))
                parts.append(f"{'#' * level} {text}")
            else:
                parts.append(text)
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                if any(cells):
                    parts.append(" | ".join(cells))
        text = clean_text("\n\n".join(parts))
        if not text:
            raise ParseError(MSG_DOC_PARSE_FAILED)
        # Word 无可靠页码，按契约 page 返回 null
        return [(None, text)]
    except ParseError:
        raise
    except Exception as exc:
        log.warning("DOCX 解析异常：%s", exc)
        raise ParseError(MSG_DOC_PARSE_FAILED) from exc


# --------------------------------------------------------------------------- DOC
def _parse_doc(data: bytes, stem: str) -> List[Tuple[Optional[int], str]]:
    """老版 .doc 先用 LibreOffice 转 docx；没有 LibreOffice 就按契约失败。"""
    soffice = find_soffice()
    if not soffice:
        log.warning(".doc 需要 LibreOffice 转换，但本机未找到 soffice")
        raise ParseError(MSG_DOC_FORMAT_UNSUPPORTED)

    work_dir = Path(os.getenv("DOC_CONVERT_DIR", Path(__file__).resolve().parent.parent / "data" / "tmp"))
    work_dir.mkdir(parents=True, exist_ok=True)
    src = work_dir / f"{os.getpid()}_{abs(hash(stem)) % 10 ** 8}.doc"
    try:
        src.write_bytes(data)
        result = subprocess.run(
            [soffice, "--headless", "--norestore", "--convert-to", "docx", "--outdir", str(work_dir), str(src)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=180,
        )
        converted = src.with_suffix(".docx")
        if result.returncode != 0 or not converted.exists():
            log.warning(".doc 转换失败：returncode=%s", result.returncode)
            raise ParseError(MSG_DOC_PARSE_FAILED)
        return _parse_docx(converted.read_bytes())
    except ParseError:
        raise
    except Exception as exc:
        log.warning(".doc 转换异常：%s", exc)
        raise ParseError(MSG_DOC_PARSE_FAILED) from exc
    finally:
        for path in (src, src.with_suffix(".docx")):
            try:
                if path.exists():
                    path.unlink()
            except OSError:
                pass
