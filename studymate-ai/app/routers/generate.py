"""P6 生成练习题 / P7 生成知识点总结 / P8 生成学习建议。"""
from __future__ import annotations

from fastapi import APIRouter

from .. import services
from ..result import ok
from ..schemas import AdviceRequest, ExerciseRequest, SummaryRequest

router = APIRouter(tags=["P6/P7/P8 内容生成"])


@router.post("/generate/exercise", summary="P6 生成练习题")
def exercise(req: ExerciseRequest) -> dict:
    return ok(services.exercise(req))


@router.post("/generate/summary", summary="P7 生成知识点总结")
def summary(req: SummaryRequest) -> dict:
    return ok(services.summary(req))


@router.post("/generate/advice", summary="P8 生成学习建议")
def advice(req: AdviceRequest) -> dict:
    return ok(services.advice(req))
