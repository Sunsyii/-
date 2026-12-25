"""统一响应信封与业务异常。

契约（第 2.2 节 + 第 8.2 节）：
- 所有接口返回 {"code": 1, "msg": "成功", "data": ...}，HTTP 状态码恒为 200；
- 业务失败 code=0 + 可直接展示给用户的中文 msg（Java 会原样透传给前端）；
- 错误文案统一从本模块常量取，不散落在业务代码里。
"""
from __future__ import annotations

from typing import Any

# ---- 与《智能学习助手-接口文档》2.7 节完全一致的标准文案 ----
MSG_SUCCESS = "成功"
MSG_PARAM_ERROR = "参数不合法"
MSG_DOC_NOT_FOUND = "文档不存在"
MSG_DOC_PARSE_FAILED = "文档解析失败，请更换文件后重试"
MSG_DOC_NOT_READY = "文档未解析完成，请稍后再试"
MSG_GENERATE_FAILED = "内容生成失败，请重试"
MSG_AI_BUSY = "AI 服务繁忙，请稍后再试"
MSG_MODEL_INVALID = "模型不可用，请检查模型名称"
MSG_MODEL_FORMAT = "模型名不合法：1~64 个字符，只能包含字母、数字、空格和 . _ : - / @ +"
MSG_BASE_URL_INVALID = "API 地址不合法：需以 http:// 或 https:// 开头，且不超过 255 个字符"
MSG_API_KEY_TOO_LONG = "API Key 太长，最多 512 个字符"
MSG_CONNECTION_FAILED = "连接失败，请检查 API 地址与密钥"
MSG_UNKNOWN = "未知错误"
MSG_NO_PERMISSION = "无权访问该资源"
MSG_NOT_FOUND_PATH = "接口不存在，请检查请求路径"
MSG_METHOD_NOT_ALLOWED = "请求方式不支持"

# P4 专用：无有效文本时给出可操作的明确原因（契约 8.2 第 4 条）
MSG_SCANNED_PDF = "扫描版 PDF 无有效文本，建议使用文字版"
MSG_DOC_FORMAT_UNSUPPORTED = "文档解析失败，请更换文件后重试"
MSG_DOC_ENCRYPTED = "文档已加密，无法解析，请上传未加密的文件"


def ok(data: Any = None) -> dict:
    """成功信封。"""
    return {"code": 1, "msg": MSG_SUCCESS, "data": data}


def fail(msg: str = MSG_UNKNOWN) -> dict:
    """失败信封（HTTP 仍为 200）。"""
    return {"code": 0, "msg": msg or MSG_UNKNOWN, "data": None}


class BizError(Exception):
    """业务失败：带一条可直接展示给用户的中文提示。"""

    def __init__(self, msg: str):
        super().__init__(msg)
        self.msg = msg or MSG_UNKNOWN


class LLMUnavailable(BizError):
    """模型调用失败/超时（由调用方翻译成对应接口的标准文案）。"""

    def __init__(self, msg: str = MSG_AI_BUSY):
        super().__init__(msg)
