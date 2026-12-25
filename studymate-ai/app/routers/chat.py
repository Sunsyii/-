"""P2 智能问答 / P3 资料问答（RAG）。"""
from __future__ import annotations

from fastapi import APIRouter

from .. import services
from ..result import ok
from ..schemas import ChatRequest, DocQaRequest

router = APIRouter(tags=["P2/P3 问答"])


@router.post("/ai/chat", summary="P2 智能问答")
def chat(req: ChatRequest) -> dict:
    return ok(services.chat(req))


@router.post("/ai/qa-docs", summary="P3 资料问答（带来源）")
def qa_docs(req: DocQaRequest) -> dict:
    return ok(services.qa_docs(req))
