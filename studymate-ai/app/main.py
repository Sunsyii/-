"""智学伴 StudyMate · Python AI 服务（FastAPI）

契约：《智能学习助手-接口文档》v2.2 第 6 节 P1~P9。
约定：
- 所有接口 HTTP 状态码恒为 200，业务结果看 body 里的 code（1 成功 / 0 失败）；
- 业务失败 msg 是可直接展示给用户的中文；
- 字段全链路小驼峰（Pydantic CamelModel 统一转换）；
- FastAPI 自带的 422 校验错误结构不同，这里统一转成 {"code":0,"msg":"参数不合法"}。
"""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import settings
from .result import (
    MSG_METHOD_NOT_ALLOWED,
    MSG_NOT_FOUND_PATH,
    MSG_PARAM_ERROR,
    MSG_UNKNOWN,
    BizError,
    fail,
)
from .routers import analytics, chat, doc, eval, generate, health, models, rag

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("studymate")


class Utf8JSONResponse(JSONResponse):
    """显式声明 charset=utf-8，避免个别客户端按 ISO-8859-1 解码导致中文乱码。"""

    media_type = "application/json; charset=utf-8"


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.store_dir.mkdir(parents=True, exist_ok=True)
    log.info("=" * 66)
    log.info("智学伴 AI 服务已启动：%s:%s", settings.host, settings.port)
    log.info("模型：%s（%s）｜Key 配置：%s", settings.llm_model, settings.llm_base_url,
             "已配置" if settings.llm_ready else "未配置（生成类接口会返回 AI 服务繁忙）")
    log.info("向量库：%s（目录 %s）", settings.vector_db_name, settings.store_dir)
    log.info("=" * 66)
    yield
    log.info("智学伴 AI 服务已停止")


app = FastAPI(
    title="智学伴 AI 服务（Python）",
    description="Java ↔ Python 内部接口 P1~P9，唯一契约见《智能学习助手-接口文档》v2.2",
    version="2.2.0",
    docs_url="/docs",
    redoc_url=None,
    lifespan=lifespan,
    default_response_class=Utf8JSONResponse,
)


# --------------------------------------------------------------------- 异常处理
@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """契约：参数缺失/格式非法 → HTTP 200 + code=0 + msg="参数不合法"。"""
    log.warning("参数校验失败 %s %s：%s", request.method, request.url.path, exc.errors()[:3])
    return Utf8JSONResponse(status_code=200, content=fail(MSG_PARAM_ERROR))


@app.exception_handler(BizError)
async def biz_error_handler(request: Request, exc: BizError) -> JSONResponse:
    """业务失败：HTTP 200 + code=0 + 可直接展示的 msg。"""
    log.info("业务失败 %s %s：%s", request.method, request.url.path, exc.msg)
    return Utf8JSONResponse(status_code=200, content=fail(exc.msg))


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    if exc.status_code == 404:
        msg = MSG_NOT_FOUND_PATH
    elif exc.status_code == 405:
        msg = MSG_METHOD_NOT_ALLOWED
    else:
        msg = str(exc.detail) if exc.detail else MSG_UNKNOWN
    log.warning("HTTP 异常 %s %s：%s", request.method, request.url.path, exc.status_code)
    return Utf8JSONResponse(status_code=200, content=fail(msg))


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    log.exception("未捕获异常 %s %s：%s", request.method, request.url.path, exc)
    return Utf8JSONResponse(status_code=200, content=fail(MSG_UNKNOWN))


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started = time.time()
    response = await call_next(request)
    log.info(
        "%s %s%s -> %s（%.2fs）",
        request.method, request.url.path,
        f"?{request.url.query}" if request.url.query else "",
        response.status_code, time.time() - started,
    )
    return response


# --------------------------------------------------------------------- 路由
app.include_router(health.router)
app.include_router(models.router)
app.include_router(chat.router)
app.include_router(doc.router)
app.include_router(generate.router)
app.include_router(analytics.router)
app.include_router(rag.router)
app.include_router(eval.router)


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=False)
