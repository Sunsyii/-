"""P4 文档解析入库 / P5 删除文档向量。

注意 P4 的参数位置（契约 v2.2）：file 走 multipart body，docId/userId 走 query。
Java 侧 Feign 就是 @RequestPart + @RequestParam，实际发出的正是这种形态。
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, File, Query, UploadFile

from .. import services
from ..result import MSG_PARAM_ERROR, BizError, ok
from ..schemas import DocDeleteRequest

log = logging.getLogger("studymate.api")

router = APIRouter(tags=["P4/P5 文档"])


@router.post("/doc/parse", summary="P4 文档解析入库（同步阻塞）")
def parse_doc(
    file: UploadFile = File(..., description="原始文件：pdf / doc / docx，≤20MB"),
    docId: int = Query(..., description="Java 已生成的文档 ID"),
    userId: int = Query(..., description="归属用户 ID"),
    course: str | None = Query(default=None, description="可选：课程名称元数据"),
    chapter: str | None = Query(default=None, description="可选：章节名称元数据"),
    version: str | None = Query(default=None, description="可选：资料版本元数据"),
) -> dict:
    if file is None or not file.filename:
        raise BizError(MSG_PARAM_ERROR)
    # 同步 def 路由跑在 FastAPI 线程池里，直接用底层文件对象读，避免阻塞事件循环
    data = file.file.read()
    return ok(services.parse_document(file.filename, data, docId, userId, course, chapter, version))


@router.post("/doc/delete", summary="P5 删除文档向量（幂等）")
def delete_doc(req: DocDeleteRequest) -> dict:
    services.delete_document(req.doc_id, req.user_id)
    return ok(None)
