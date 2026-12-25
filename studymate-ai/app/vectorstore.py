"""本地资料索引（P4 入库 / P5 删除 / P3 检索 / 检索调试）。

索引按 docId 分文件保存（切片文本 + 页码 + 标题路径），检索时同时计算：
- BM25 稀疏通道；
- 哈希 TF-IDF 余弦向量通道（本地零依赖的稠密向量近似）；
- 知识点 / 标题精确匹配通道；
- RRF 融合排序；
- 可选的本地词面重排（用于毕设调试台的“重排”开关，后续可替换为 Cross-Encoder）。
"""
from __future__ import annotations

import json
import logging
import math
import os
import re
import threading
import zlib
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from .config import settings
from .textutils import chunk_pages_structured, clean_text, tokenize

log = logging.getLogger("studymate.store")


@dataclass
class Hit:
    doc_id: int
    doc_name: str
    page: Optional[int]
    text: str
    score: float
    chunk_index: int
    # ---- 可解释检索字段（新增，旧字段保持兼容） ----
    heading: str = ""
    bm25: float = 0.0
    vector: float = 0.0
    exact: float = 0.0
    rrf: float = 0.0
    rerank: float = 0.0
    rank_bm25: Optional[int] = None
    rank_vector: Optional[int] = None
    rank_exact: Optional[int] = None
    rank_final: Optional[int] = None


_Q_STOP = {
    "什么", "怎么", "怎样", "如何", "为何", "为什么", "哪些", "哪个", "请问", "一下", "这个",
    "那个", "可以", "能否", "是否", "关于", "对于", "以及", "一个", "我们", "你们", "他们",
    "the", "and", "for", "with", "what", "how", "why", "is", "are", "of", "to", "in", "on",
}


def _hash_idx(token: str) -> int:
    return zlib.crc32(token.encode("utf-8")) % settings.vector_dim


def _idf(df: int, total: int) -> float:
    return math.log(1.0 + (total - df + 0.5) / (df + 0.5))


def _squash(text: str) -> str:
    return re.sub(r"[\s\W_]+", "", (text or "").lower(), flags=re.UNICODE)


def _chunk_stats(chunks: Sequence[dict]) -> dict:
    lengths = [len(str(item.get("text") or "")) for item in chunks]
    if not lengths:
        return {"chunkCount": 0, "avgChars": 0, "minChars": 0, "maxChars": 0, "headingChunks": 0}
    return {
        "chunkCount": len(lengths),
        "avgChars": round(sum(lengths) / len(lengths), 1),
        "minChars": min(lengths),
        "maxChars": max(lengths),
        "headingChunks": sum(1 for item in chunks if item.get("heading")),
    }


class VectorStore:
    """以 docId 为键的切片库；线程安全。"""

    def __init__(self, root: Optional[Path] = None):
        self.root = Path(root or settings.store_dir)
        self.root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._docs: Dict[int, dict] = {}
        self._tokens: Dict[int, List[Counter]] = {}

    # ------------------------------------------------------------------ 路径
    def _path(self, doc_id: int) -> Path:
        return self.root / f"{doc_id}.json"

    def has_doc(self, doc_id: int) -> bool:
        if int(doc_id) in self._docs:
            return True
        return self._path(int(doc_id)).exists()

    # ------------------------------------------------------------------ 写入
    def _write(self, payload: dict) -> None:
        doc_id = int(payload["docId"])
        path = self._path(doc_id)
        tmp = path.with_suffix(".json.tmp")
        with self._lock:
            with open(tmp, "w", encoding="utf-8") as fp:
                json.dump(payload, fp, ensure_ascii=False)
            os.replace(tmp, path)
            self._docs[doc_id] = payload
            self._tokens.pop(doc_id, None)

    def save_doc(
        self,
        doc_id: int,
        doc_name: str,
        file_type: str,
        chunks: Sequence[dict],
        user_id: Optional[int] = None,
        title: Optional[str] = None,
        summary: str = "",
        knowledge_points: Optional[Sequence[str]] = None,
        course: Optional[str] = None,
        chapter: Optional[str] = None,
        version: Optional[str] = None,
        full_text: Optional[str] = None,
    ) -> dict:
        """整体覆盖写入某个 docId 的切片（重复解析同一 docId 时幂等覆盖）。"""
        normalized_chunks = []
        for idx, item in enumerate(chunks):
            normalized_chunks.append(
                {
                    "i": int(item.get("i", idx) if item.get("i") is not None else idx),
                    "page": item.get("page"),
                    "text": str(item.get("text", "")),
                    "heading": str(item.get("heading") or ""),
                }
            )
        payload = {
            "docId": int(doc_id),
            "docName": doc_name or f"doc-{doc_id}",
            "fileType": file_type,
            "title": title or (doc_name or f"doc-{doc_id}"),
            "userId": user_id,
            "chunkCount": len(normalized_chunks),
            "chunks": normalized_chunks,
            "summary": summary or "",
            "knowledgePoints": list(knowledge_points or []),
            "course": course or "",
            "chapter": chapter or "",
            "version": version or "1.0",
            "fullText": full_text if full_text is not None else "\n".join(
                str(item.get("text") or "") for item in normalized_chunks
            ),
            "chunkStrategy": "structure",
            "createdAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        self._write(payload)
        log.info("索引写入 docId=%s name=%s chunks=%d", doc_id, doc_name, len(normalized_chunks))
        return payload

    def update_profile(
        self,
        doc_id: int,
        *,
        title: Optional[str] = None,
        summary: Optional[str] = None,
        knowledge_points: Optional[Sequence[str]] = None,
        course: Optional[str] = None,
        chapter: Optional[str] = None,
        version: Optional[str] = None,
    ) -> None:
        """解析完成后补写标题/摘要/知识点等画像，供检索精确通道与置信度使用。"""
        with self._lock:
            doc = self.get_doc(doc_id)
            if not doc:
                return
            if title is not None:
                doc["title"] = title
            if summary is not None:
                doc["summary"] = summary
            if knowledge_points is not None:
                doc["knowledgePoints"] = list(knowledge_points)
            if course is not None:
                doc["course"] = course
            if chapter is not None:
                doc["chapter"] = chapter
            if version is not None:
                doc["version"] = version
            self._write(doc)

    # ------------------------------------------------------------------ 删除
    def delete_doc(self, doc_id: int) -> bool:
        """删除该文档的全部切片；不存在返回 False（幂等由调用方保证）。"""
        doc_id = int(doc_id)
        with self._lock:
            self._docs.pop(doc_id, None)
            self._tokens.pop(doc_id, None)
            path = self._path(doc_id)
            if path.exists():
                try:
                    path.unlink()
                    log.info("索引删除 docId=%s", doc_id)
                    return True
                except OSError as exc:  # pragma: no cover
                    log.warning("索引删除失败 docId=%s: %s", doc_id, exc)
                    return False
            return False

    # ------------------------------------------------------------------ 读取
    def get_doc(self, doc_id: int) -> Optional[dict]:
        doc_id = int(doc_id)
        with self._lock:
            if doc_id in self._docs:
                return self._docs[doc_id]
            path = self._path(doc_id)
            if not path.exists():
                return None
            try:
                with open(path, "r", encoding="utf-8") as fp:
                    payload = json.load(fp)
            except (OSError, json.JSONDecodeError) as exc:  # pragma: no cover
                log.warning("索引读取失败 docId=%s：%s", doc_id, exc)
                return None
            payload.setdefault("chunks", [])
            payload.setdefault("title", payload.get("docName") or f"doc-{doc_id}")
            payload.setdefault("knowledgePoints", [])
            payload.setdefault("course", "")
            payload.setdefault("chapter", "")
            payload.setdefault("version", "1.0")
            self._docs[doc_id] = payload
            return payload

    def list_docs(self) -> List[dict]:
        result = []
        for path in sorted(self.root.glob("*.json")):
            try:
                doc_id = int(path.stem)
            except ValueError:
                continue
            doc = self.get_doc(doc_id)
            if doc:
                result.append(doc)
        return result

    def get_full_text(self, doc_id: int) -> str:
        doc = self.get_doc(doc_id)
        if not doc:
            return ""
        text = str(doc.get("fullText") or "").strip()
        if text:
            return text
        return "\n".join(str(item.get("text") or "") for item in doc.get("chunks", []))

    def _tokens_for(self, doc_id: int, doc: dict) -> List[Counter]:
        with self._lock:
            cached = self._tokens.get(doc_id)
            if cached is not None and len(cached) == len(doc.get("chunks", [])):
                return cached
            counters = [Counter(tokenize(str(chunk.get("text", "")))) for chunk in doc.get("chunks", [])]
            self._tokens[doc_id] = counters
            return counters

    # ------------------------------------------------------------------ 检索
    def _entries(
        self,
        doc_ids: Sequence[int],
        chunk_strategy: str = "stored",
        chunk_size: int = 700,
        chunk_overlap: int = 120,
    ) -> List[tuple]:
        """返回 [(doc, chunk, fallback_index)]，stored 用原切片，其余按需临时重建。"""
        entries: List[tuple] = []
        for doc_id in doc_ids:
            doc = self.get_doc(int(doc_id))
            if not doc:
                continue
            if (chunk_strategy or "stored").lower() == "stored":
                counters = self._tokens_for(int(doc_id), doc)
                for idx, (chunk, _counter) in enumerate(zip(doc.get("chunks", []), counters)):
                    if chunk.get("text"):
                        entries.append((doc, chunk, idx))
            else:
                full_text = self.get_full_text(int(doc_id))
                if not full_text:
                    continue
                rebuilt = chunk_pages_structured(
                    [(None, full_text)], size=chunk_size, overlap=chunk_overlap,
                    strategy=chunk_strategy,
                )
                for chunk in rebuilt:
                    if chunk.get("text"):
                        entries.append((doc, chunk, int(chunk.get("i", 0))))
        return entries

    @staticmethod
    def _exact_score(query: str, text: str, title: str, kps: str, heading: str, q_tokens: Sequence[str]) -> float:
        flat_query = _squash(query)
        flat_text = _squash(text)
        if len(flat_query) >= 4 and flat_query in flat_text:
            return 1.0
        terms = [t for t in dict.fromkeys(q_tokens) if len(t) >= 2 and t not in _Q_STOP and not t.isdigit()]
        if not terms:
            return 0.0
        low_text = (text or "").lower()
        low_meta = " ".join((title or "", kps or "", heading or "")).lower()
        matched = 0.0
        for term in terms:
            if term in low_meta:
                matched += 1.5
            elif term in low_text:
                matched += 0.6
        return min(1.0, matched / len(terms))

    def search_many(
        self,
        doc_ids: Sequence[int],
        queries: Sequence[str],
        top_k: int,
        *,
        rrf_k: int = 60,
        bm25_weight: float = 1.0,
        vector_weight: float = 1.0,
        exact_weight: float = 1.0,
        rerank: bool = True,
        include_zero: bool = False,
        chunk_strategy: str = "stored",
        chunk_size: int = 700,
        chunk_overlap: int = 120,
    ) -> List[Hit]:
        queries = [str(q or "").strip() for q in queries if str(q or "").strip()]
        if not queries or top_k <= 0:
            return []
        entries = self._entries(doc_ids, chunk_strategy, chunk_size, chunk_overlap)
        if not entries:
            return []

        total = len(entries)
        counters: List[Counter] = []
        texts: List[str] = []
        for doc, chunk, _idx in entries:
            text = str(chunk.get("text") or "")
            texts.append(text)
            counters.append(Counter(tokenize(text)))
        df: Counter = Counter()
        for counter in counters:
            df.update(counter.keys())
        avgdl = sum(sum(c.values()) for c in counters) / total or 1.0

        qcounters = [Counter(tokenize(q)) for q in queries]
        # ---- BM25：对原查询与改写查询求平均，保留双查询语义 ----
        bm25_all = np.zeros(total, dtype=np.float32)
        for qcounter in qcounters:
            bm25 = np.zeros(total, dtype=np.float32)
            for pos, counter in enumerate(counters):
                dl = sum(counter.values()) or 1
                score = 0.0
                for term, qf in qcounter.items():
                    tf = counter.get(term, 0)
                    if not tf:
                        continue
                    score += _idf(df[term], total) * (tf * (1.5 + 1)) / (
                        tf + 1.5 * (1 - 0.75 + 0.75 * dl / avgdl)
                    ) * (1.0 + math.log(qf))
                bm25[pos] = score
            bm25_all += bm25 / len(qcounters)

        # ---- 哈希 TF-IDF 向量余弦 ----
        mat = np.zeros((total, settings.vector_dim), dtype=np.float32)
        for pos, counter in enumerate(counters):
            for term, tf in counter.items():
                mat[pos, _hash_idx(term)] += (1.0 + math.log(tf)) * _idf(df[term], total)
        mat_norm = np.linalg.norm(mat, axis=1)
        vec_all = np.zeros(total, dtype=np.float32)
        for qcounter in qcounters:
            qvec = np.zeros(settings.vector_dim, dtype=np.float32)
            for term, qf in qcounter.items():
                qvec[_hash_idx(term)] += (1.0 + math.log(qf)) * _idf(df.get(term, 0), total)
            q_norm = float(np.linalg.norm(qvec)) or 1.0
            vec_all += ((mat @ qvec) / (np.where(mat_norm == 0, 1.0, mat_norm) * q_norm)).astype(np.float32) / len(qcounters)

        # ---- 知识点 / 标题精确匹配通道 ----
        exact_all = np.zeros(total, dtype=np.float32)
        for pos, (doc, chunk, _idx) in enumerate(entries):
            title = str(doc.get("title") or doc.get("docName") or "")
            kps = " ".join(str(item) for item in (doc.get("knowledgePoints") or []))
            heading = str(chunk.get("heading") or "")
            exact_all[pos] = max(
                (
                    self._exact_score(str(q), texts[pos], title, kps, heading, tokenize(str(q)))
                    for q in queries
                ),
                default=0.0,
            )

        def ranks_of(scores: np.ndarray) -> Dict[int, int]:
            order = sorted(
                [i for i in range(total) if float(scores[i]) > 1e-9],
                key=lambda i: (-float(scores[i]), i),
            )
            return {idx: pos + 1 for pos, idx in enumerate(order)}

        r_bm25, r_vec, r_exact = ranks_of(bm25_all), ranks_of(vec_all), ranks_of(exact_all)
        rrf_all = np.zeros(total, dtype=np.float32)
        for idx in range(total):
            score = 0.0
            if idx in r_bm25 and bm25_weight > 0:
                score += bm25_weight / (rrf_k + r_bm25[idx])
            if idx in r_vec and vector_weight > 0:
                score += vector_weight / (rrf_k + r_vec[idx])
            if idx in r_exact and exact_weight > 0:
                score += exact_weight / (rrf_k + r_exact[idx])
            rrf_all[idx] = score

        # ---- 本地词面重排（可关）：用查询词覆盖度与标题命中做轻量精排 ----
        qterms = set()
        for q in queries:
            qterms.update(t for t in tokenize(q) if len(t) >= 2 and t not in _Q_STOP)
        qterms = list(qterms)
        lexical_all = np.zeros(total, dtype=np.float32)
        for pos, (doc, chunk, _idx) in enumerate(entries):
            if not qterms:
                continue
            low = texts[pos].lower()
            meta = (str(doc.get("title") or "") + " " + " ".join(doc.get("knowledgePoints") or [])
                    + " " + str(chunk.get("heading") or "")).lower()
            hit = sum(1.0 for term in qterms if term in low or term in meta)
            coverage = hit / len(qterms)
            phrase = 1.0 if _squash(str(queries[0])) in _squash(texts[pos]) else 0.0
            lexical_all[pos] = min(1.0, 0.75 * coverage + 0.15 * exact_all[pos] + 0.10 * phrase)

        max_rrf = float(rrf_all.max()) or 1.0
        final_all = np.zeros(total, dtype=np.float32)
        for idx in range(total):
            if rerank:
                final_all[idx] = 0.65 * (rrf_all[idx] / max_rrf) + 0.35 * lexical_all[idx]
            else:
                final_all[idx] = rrf_all[idx]
            # 三路都没有证据时，置 0，避免“无答案也硬凑来源”
            if bm25_all[idx] <= 0 and vec_all[idx] <= 0 and exact_all[idx] <= 0:
                final_all[idx] = 0.0

        order = sorted(range(total), key=lambda i: (-float(final_all[i]), -float(rrf_all[i]), i))
        hits: List[Hit] = []
        seen = set()
        for pos in order:
            if not include_zero and float(final_all[pos]) <= 0:
                continue
            doc, chunk, idx = entries[pos]
            fingerprint = (int(doc["docId"]), re.sub(r"\s+", "", texts[pos][:120]))
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            hits.append(
                Hit(
                    doc_id=int(doc["docId"]),
                    doc_name=str(doc.get("docName") or ""),
                    page=chunk.get("page"),
                    text=texts[pos],
                    score=float(final_all[pos]),
                    chunk_index=int(chunk.get("i", idx) if chunk.get("i") is not None else idx),
                    heading=str(chunk.get("heading") or ""),
                    bm25=float(bm25_all[pos]),
                    vector=float(vec_all[pos]),
                    exact=float(exact_all[pos]),
                    rrf=float(rrf_all[pos]),
                    rerank=float(lexical_all[pos]),
                    rank_bm25=r_bm25.get(pos),
                    rank_vector=r_vec.get(pos),
                    rank_exact=r_exact.get(pos),
                )
            )
            if len(hits) >= max(1, int(top_k)):
                break
        for idx, hit in enumerate(hits):
            hit.rank_final = idx + 1
        return hits

    def search(
        self,
        doc_ids: Sequence[int],
        query: str,
        top_k: int,
        *,
        rrf_k: int = 60,
        bm25_weight: float = 1.0,
        vector_weight: float = 1.0,
        exact_weight: float = 1.0,
        rerank: bool = True,
        include_zero: bool = False,
    ) -> List[Hit]:
        return self.search_many(
            doc_ids, [query], top_k, rrf_k=rrf_k, bm25_weight=bm25_weight,
            vector_weight=vector_weight, exact_weight=exact_weight, rerank=rerank,
            include_zero=include_zero,
        )

    # ------------------------------------------------------------------ 分块 / 索引管理
    def preview_chunks(
        self, doc_id: int, strategy: str = "stored", size: int = 700, overlap: int = 120,
    ) -> dict:
        doc = self.get_doc(doc_id)
        if not doc:
            return {}
        current_chunks = [
            {"i": idx, "page": item.get("page"), "text": str(item.get("text") or ""),
             "heading": str(item.get("heading") or "")}
            for idx, item in enumerate(doc.get("chunks", []))
        ]
        strategy = (strategy or "stored").lower()
        if strategy == "stored":
            preview = current_chunks
        else:
            preview = chunk_pages_structured(
                [(None, self.get_full_text(doc_id))], size=size, overlap=overlap, strategy=strategy,
            )
        return {
            "docId": int(doc_id),
            "docName": doc.get("docName") or "",
            "strategy": strategy,
            "chunkSize": size,
            "chunkOverlap": overlap,
            "chunkCount": len(preview),
            "chunks": preview[:300],
            "stats": _chunk_stats(preview),
            "currentStats": _chunk_stats(current_chunks),
        }

    def rebuild(
        self, doc_id: int, strategy: str = "stored", size: int = 700, overlap: int = 120,
    ) -> dict:
        with self._lock:
            doc = self.get_doc(doc_id)
            if not doc:
                return {}
            strategy = (strategy or "stored").lower()
            if strategy != "stored":
                full_text = self.get_full_text(doc_id)
                chunks = chunk_pages_structured(
                    [(None, full_text)], size=size, overlap=overlap, strategy=strategy,
                )
                self.save_doc(
                    doc_id, str(doc.get("docName") or ""), str(doc.get("fileType") or ""), chunks,
                    user_id=doc.get("userId"), title=doc.get("title"), summary=str(doc.get("summary") or ""),
                    knowledge_points=doc.get("knowledgePoints") or [], course=doc.get("course") or "",
                    chapter=doc.get("chapter") or "", version=doc.get("version") or "1.0", full_text=full_text,
                )
                payload = self.get_doc(doc_id) or {}
                if payload:
                    payload["chunkStrategy"] = strategy
                    self._write(payload)
            self._tokens.pop(int(doc_id), None)
            payload = self.get_doc(doc_id) or {}
            return {
                "docId": int(doc_id),
                "chunkCount": len(payload.get("chunks", [])),
                "strategy": strategy,
                "message": "索引已重建",
            }


store = VectorStore()
