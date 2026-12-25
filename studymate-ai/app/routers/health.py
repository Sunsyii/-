"""P1 健康检查（Java 启动自检 / 运维探活）。"""
from __future__ import annotations

from fastapi import APIRouter

from .. import services
from ..result import ok

router = APIRouter(tags=["P1 探活"])


@router.get("/health", summary="P1 健康检查")
def health() -> dict:
    return ok(services.health())
