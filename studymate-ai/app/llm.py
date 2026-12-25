"""大模型调用层（OpenAI 兼容协议，默认指向 DeepSeek）。

- Key / base_url / 超时 / 重试全部来自配置（.env），不硬编码；
- 统一封装成 chat() 与 chat_json()，业务层不直接碰 SDK；
- 失败抛 LLMError，由业务层翻译成契约里的标准文案。
"""
from __future__ import annotations

import json
import logging
import re
import threading
import time
from typing import Any, Dict, List, Optional

from openai import OpenAI

from .config import settings
from .result import MSG_MODEL_INVALID

log = logging.getLogger("studymate.llm")

_clients: Dict[tuple, OpenAI] = {}
_client_lock = threading.Lock()
_MAX_CLIENTS = 32

_FENCE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)


class LLMError(RuntimeError):
    """模型调用失败（网络/超时/返回为空）。"""


class LLMModelError(LLMError):
    """模型名不被上游接受（用户填了不存在的模型）。"""

    def __init__(self, message: str, user_msg: str | None = None):
        super().__init__(message)
        # 可直接展示给用户的中文提示（上游若告知支持列表，会拼进去）
        self.user_msg = user_msg or MSG_MODEL_INVALID


# 上游对「模型不存在」的常见措辞，命中后不再重试，直接告诉用户改模型名
_MODEL_ERROR_HINTS = (
    "not exist", "not found", "does not exist", "invalid model",
    "unknown model", "unsupported model", "model_not_found",
    "supported api model", "you passed",
)

# 从上游报错里捞出「支持的模型列表」，例如：
# The supported API model names are deepseek-flash, deepseek-v4-pro, but you passed xxx.
_SUPPORTED_MODELS_RE = re.compile(
    r"supported API model names are (.+?)(?:,?\s*but you passed|\.|$)",
    re.IGNORECASE | re.DOTALL,
)


def _is_model_error(exc: Exception) -> bool:
    text = str(exc).lower()
    if "model" not in text and "模型" not in text:
        return False
    return any(hint in text for hint in _MODEL_ERROR_HINTS)


def _supported_models_hint(exc: Exception) -> str:
    match = _SUPPORTED_MODELS_RE.search(str(exc))
    if not match:
        return ""
    names = re.sub(r"\s+", " ", match.group(1)).strip(" ,.")
    return names.replace(", ", "、").replace(",", "、")


def _client_for(base_url: str, api_key: str) -> OpenAI:
    """按「地址 + 密钥」缓存客户端：全局默认一套，用户自定义的各自一套。"""
    cache_key = (base_url, api_key)
    with _client_lock:
        client = _clients.get(cache_key)
        if client is None:
            if len(_clients) >= _MAX_CLIENTS:  # 防止反复换配置把内存撑大
                _clients.clear()
            client = OpenAI(
                api_key=api_key,
                base_url=base_url,
                timeout=settings.llm_timeout,
                max_retries=0,  # 重试由本模块控制，便于统计耗时
            )
            _clients[cache_key] = client
        return client


def _resolve_auth(base_url: Optional[str], api_key: Optional[str]) -> tuple:
    """用户配置优先，其次回落 .env；密钥缺失直接报错。"""
    key = (api_key or "").strip() or settings.llm_api_key
    if not key:
        raise LLMError("未配置 API Key，无法调用大模型")
    url = (base_url or "").strip() or settings.llm_base_url
    return url.rstrip("/"), key


def chat(
    messages: List[Dict[str, str]],
    *,
    temperature: float = 0.3,
    max_tokens: Optional[int] = None,
    json_mode: bool = False,
    timeout: Optional[float] = None,
    model: Optional[str] = None,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
) -> str:
    """调用模型返回文本；失败重试 settings.llm_max_retries 次后抛 LLMError。

    model / base_url / api_key 为空时用 .env 里的配置，非空时用调用方传的
    （对应用户在「设置」页填写的自有模型服务）。
    """
    use_base_url, use_api_key = _resolve_auth(base_url, api_key)
    use_model = model or settings.llm_model
    client = _client_for(use_base_url, use_api_key)

    last_error: Exception | None = None
    attempts = settings.llm_max_retries + 1
    for attempt in range(attempts):
        started = time.time()
        try:
            kwargs: Dict[str, Any] = {
                "model": use_model,
                "messages": messages,
                "temperature": temperature,
                "timeout": timeout or settings.llm_timeout,
            }
            if max_tokens:
                kwargs["max_tokens"] = max_tokens
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            response = client.chat.completions.create(**kwargs)
            content = (response.choices[0].message.content or "").strip()
            if not content:
                raise LLMError("模型返回内容为空")
            log.info(
                "LLM ok model=%s base=%s json=%s cost=%.1fs chars=%d",
                use_model, use_base_url, json_mode, time.time() - started, len(content),
            )
            return content
        except LLMError as exc:
            last_error = exc
        except Exception as exc:  # openai 各类异常、网络异常统一收敛
            last_error = exc
            if _is_model_error(exc):
                # 模型名不对，重试也没用，直接抛给业务层换成可读文案
                log.error("LLM 模型不可用 model=%s：%s", use_model, exc)
                names = _supported_models_hint(exc)
                user_msg = f"模型不可用，当前仅支持 {names}" if names else None
                raise LLMModelError(f"模型 {use_model} 不可用：{exc}", user_msg) from exc
        log.warning("LLM 第 %d/%d 次调用失败：%s", attempt + 1, attempts, last_error)
        if attempt + 1 < attempts:
            time.sleep(1.0 * (attempt + 1))
    raise LLMError(str(last_error) if last_error else "模型调用失败")


def _loads(text: str) -> Dict[str, Any]:
    """尽量宽容地解析模型返回的 JSON（允许 ```json 包裹或前后有杂字）。"""
    cleaned = _FENCE.sub("", text.strip())
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise LLMError("模型返回内容不是合法 JSON")
        try:
            data = json.loads(cleaned[start:end + 1])
        except json.JSONDecodeError as exc:
            raise LLMError(f"模型返回内容不是合法 JSON：{exc}") from exc
    if not isinstance(data, dict):
        raise LLMError("模型返回的 JSON 不是对象")
    return data


def chat_json(
    messages: List[Dict[str, str]],
    *,
    temperature: float = 0.2,
    max_tokens: Optional[int] = None,
    timeout: Optional[float] = None,
    model: Optional[str] = None,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """要求模型输出 JSON 对象并解析；解析失败抛 LLMError。"""
    text = chat(
        messages,
        temperature=temperature,
        max_tokens=max_tokens,
        json_mode=True,
        timeout=timeout,
        model=model,
        base_url=base_url,
        api_key=api_key,
    )
    return _loads(text)


def ping(
    model: Optional[str] = None,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    timeout: float = 30,
) -> str:
    """连通性测试：发一次极短请求。

    只要上游没报错就算连通（推理模型可能把额度全用在 reasoning 上、正文为空）。
    """
    use_base_url, use_api_key = _resolve_auth(base_url, api_key)
    use_model = model or settings.llm_model
    client = _client_for(use_base_url, use_api_key)
    try:
        response = client.chat.completions.create(
            model=use_model,
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=64,
            temperature=0,
            timeout=timeout,
        )
    except Exception as exc:  # noqa: BLE001 - 统一翻译成可读文案
        if _is_model_error(exc):
            names = _supported_models_hint(exc)
            user_msg = f"模型不可用，当前仅支持 {names}" if names else None
            raise LLMModelError(f"模型 {use_model} 不可用：{exc}", user_msg) from exc
        raise LLMError(str(exc)) from exc
    return ((response.choices[0].message.content or "").strip())[:60]


def available() -> bool:
    return settings.llm_ready
