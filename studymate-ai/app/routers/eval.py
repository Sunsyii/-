"""评测与消融实验接口。"""
from __future__ import annotations

from fastapi import APIRouter

from .. import evaluation
from ..result import ok
from ..schemas import RagEvalRequest, ToolEvalRequest

router = APIRouter(tags=["RAG 评测与实验"])


@router.post("/rag/evaluate", summary="检索 / 问答评测与消融实验（一次可跑多个配置）")
def evaluate(req: RagEvalRequest) -> dict:
    return ok(evaluation.evaluate(req))


@router.post("/rag/tools/evaluate", summary="学习工具效果评测（出题 / 总结 / 建议的结构合规抽检）")
def evaluate_tools(req: ToolEvalRequest) -> dict:
    return ok(evaluation.evaluate_tools(req))
