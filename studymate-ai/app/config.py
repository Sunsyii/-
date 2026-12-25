"""全局配置：模型地址 / API Key / 超时 / 向量库目录，全部走 .env，代码里不硬编码。

对应契约：第 8.2 节第 6 条「模型 API key、超时、重试全部走配置文件，不硬编码」。
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# 项目根目录（app/..），.env 放在根目录
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _str(name: str, default: str = "") -> str:
    value = os.getenv(name)
    return default if value is None else value.strip()


def _int(name: str, default: int) -> int:
    try:
        return int(_str(name) or default)
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(_str(name) or default)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    # HTTP 服务
    host: str
    port: int

    # 大模型（OpenAI 兼容协议，默认 DeepSeek）
    llm_api_key: str
    llm_base_url: str
    llm_model: str
    llm_timeout: float          # 单次调用超时（秒）
    llm_max_retries: int        # 失败重试次数（不含首次）
    llm_gen_timeout: float      # 长文本生成（问答/出题/总结/建议）超时
    llm_kp_timeout: float       # 知识点抽取这类短任务超时

    # 向量库（以 docId 为键，本服务自管，不碰 MySQL）
    store_dir: Path
    vector_db_name: str

    # 文本切块
    chunk_size: int
    chunk_overlap: int
    vector_dim: int

    # 检索
    default_top_k: int
    max_top_k: int

    @property
    def llm_ready(self) -> bool:
        return bool(self.llm_api_key)


settings = Settings(
    host=_str("AI_HOST", "0.0.0.0"),
    port=_int("AI_PORT", 8000),
    llm_api_key=_str("DEEPSEEK_API_KEY"),
    llm_base_url=_str("LLM_BASE_URL", "https://api.deepseek.com"),
    llm_model=_str("LLM_MODEL", "deepseek-chat"),
    llm_timeout=_float("LLM_TIMEOUT", 60.0),
    llm_max_retries=_int("LLM_MAX_RETRIES", 1),
    llm_gen_timeout=_float("LLM_GEN_TIMEOUT", 75.0),
    llm_kp_timeout=_float("LLM_KP_TIMEOUT", 25.0),
    store_dir=Path(_str("STORE_DIR", str(BASE_DIR / "data" / "store"))),
    vector_db_name=_str("VECTOR_DB_NAME", "local-tfidf-bm25"),
    chunk_size=_int("CHUNK_SIZE", 700),
    chunk_overlap=_int("CHUNK_OVERLAP", 120),
    vector_dim=_int("VECTOR_DIM", 2048),
    default_top_k=_int("DEFAULT_TOP_K", 4),
    max_top_k=_int("MAX_TOP_K", 10),
)
