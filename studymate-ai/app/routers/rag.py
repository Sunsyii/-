"""RAG 检索调试台 / 分块预览 / 索引重建（毕业设计实验接口）。"""
from __future__ import annotations

from fastapi import APIRouter, Query

from .. import rag
from ..result import ok
from ..schemas import ChunkPreviewRequest, RagDebugRequest, RagMetaRequest, RagReindexRequest

router = APIRouter(tags=["RAG 检索调试"])


@router.post("/rag/debug", summary="三路召回对照 + RRF + 可选重排（调试台）")
def debug(req: RagDebugRequest) -> dict:
    return ok(rag.debug(req))


@router.post("/rag/chunks/preview", summary="分块策略预览与统计")
def preview_chunks(req: ChunkPreviewRequest) -> dict:
    return ok(rag.chunk_preview(req))


@router.post("/rag/reindex", summary="重建指定资料的索引")
def reindex(req: RagReindexRequest) -> dict:
    return ok(rag.reindex(req))


@router.post("/rag/meta", summary="同步资料元数据（课程/章节/版本等）")
def sync_meta(req: RagMetaRequest) -> dict:
    return ok(rag.sync_meta(req))


@router.get("/rag/logs", summary="最近的 RAG 请求日志（内存环形缓冲）")
def logs(limit: int = Query(default=60, ge=1, le=200)) -> dict:
    return ok(rag.recent_logs(limit))
