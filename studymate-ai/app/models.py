"""模型清单与模型名校验。

- 默认模型取 .env 里的 LLM_MODEL（当前 deepseek-flash）；
- 建议清单取 .env 里的 LLM_MODELS（逗号分隔，支持 `id` 或 `id=显示名`），只用于前端提示；
- **用户可以直接填任意模型名**：这里只做格式校验，不再做白名单拦截
  （模型是否真实存在由上游判断，填错会返回「模型不可用，请检查模型名称」）。
"""
from __future__ import annotations

import os
import re
from typing import Dict, List

from .config import settings

# 没配 LLM_MODELS 时的兜底建议清单（DeepSeek 官方模型）
_FALLBACK_IDS = ["deepseek-flash", "deepseek-chat", "deepseek-reasoner", "deepseek-v4-pro"]

# 常见模型的友好名称；不在表里的直接用 id 当名称
_LABELS = {
    "deepseek-flash": "DeepSeek Flash · 轻量快速",
    "deepseek-v4-pro": "DeepSeek V4 Pro · 旗舰",
    "deepseek-chat": "DeepSeek Chat · 通用对话",
    "deepseek-reasoner": "DeepSeek Reasoner · 深度推理",
    "deepseek-coder": "DeepSeek Coder · 代码",
}

DEFAULT_MODEL: str = (settings.llm_model or "deepseek-flash").strip()

# 允许的模型名：字母数字开头，可含空格与常见分隔符（第三方平台常见 `/`、`@`、`+`），长度 ≤ 64
_MODEL_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:\-/@+ ]{0,63}$")


def _parse(raw: str) -> List[Dict[str, str]]:
    items: List[Dict[str, str]] = []
    seen = set()
    for chunk in (raw or "").replace("；", ",").replace(";", ",").split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "=" in chunk:
            model_id, label = chunk.split("=", 1)
        elif ":" in chunk:  # 兼容 id:显示名 的写法
            model_id, label = chunk.split(":", 1)
        else:
            model_id, label = chunk, _LABELS.get(chunk, chunk)
        model_id = model_id.strip()
        label = label.strip() or model_id
        if not model_id or model_id in seen:
            continue
        seen.add(model_id)
        items.append({"id": model_id, "label": label})
    return items


AVAILABLE: List[Dict[str, str]] = _parse(os.getenv("LLM_MODELS", "")) or _parse(
    ",".join([DEFAULT_MODEL] + [m for m in _FALLBACK_IDS if m != DEFAULT_MODEL])
)

# 默认模型必须出现在建议清单里，否则前端输入框的提示会看不到它
if DEFAULT_MODEL not in [item["id"] for item in AVAILABLE]:
    AVAILABLE.insert(0, {"id": DEFAULT_MODEL, "label": _LABELS.get(DEFAULT_MODEL, DEFAULT_MODEL)})


def is_valid_model(model: str | None) -> bool:
    """只校验格式：非空、字符与长度合法。空值视为「用默认模型」。"""
    if model is None:
        return True
    text = str(model).strip()
    return text == "" or bool(_MODEL_PATTERN.match(text))


def resolve(model: str | None) -> str:
    """校验通过就用请求里的（去空格），否则回落到默认模型。"""
    text = (model or "").strip()
    return text if _MODEL_PATTERN.match(text) else DEFAULT_MODEL
