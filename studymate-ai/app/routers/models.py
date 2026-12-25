"""模型清单与连通性测试（提问/设置界面用）。"""
from __future__ import annotations

from fastapi import APIRouter

from .. import services
from ..result import ok
from ..schemas import TestModelRequest

router = APIRouter(tags=["模型"])


@router.get("/ai/models", summary="可选模型清单")
def list_models() -> dict:
    return ok(services.model_options())


@router.post("/ai/test-model", summary="模型连通性测试（P11）")
def test_model(req: TestModelRequest) -> dict:
    return ok(services.test_model(req))
