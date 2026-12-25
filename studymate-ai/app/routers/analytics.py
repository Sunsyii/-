"""P9 知识点批量抽取（低频兜底：历史数据补抽）。"""
from __future__ import annotations

from fastapi import APIRouter

from .. import services
from ..result import ok
from ..schemas import ExtractKpRequest

router = APIRouter(tags=["P9 分析辅助"])


@router.post("/analytics/extract-kp", summary="P9 知识点批量抽取")
def extract_kp(req: ExtractKpRequest) -> dict:
    return ok(services.extract_kp(req))
