"""Pydantic 请求 / 响应模型。

契约（第 8.2 节第 1 条）：全链路小驼峰 —— 模型统一继承 CamelModel，
Python 内部写 snake_case，对外自动变成 camelCase（userId / knowledgePoints ...）。
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """内部 snake_case，对外 camelCase（同时兼容按字段名传参）。"""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


# --------------------------------------------------------------------------
# P1 健康检查
# --------------------------------------------------------------------------
class HealthData(CamelModel):
    status: str = "UP"
    model: str
    vector_db: str
    llm_configured: bool


# --------------------------------------------------------------------------
# 可选模型清单（提问界面下拉框）
# --------------------------------------------------------------------------
class ModelInfo(CamelModel):
    id: str
    label: str
    is_default: bool = False


class ModelsData(CamelModel):
    default_model: str
    models: List[ModelInfo] = Field(default_factory=list)


# --------------------------------------------------------------------------
# 模型连通性测试（设置页「测试连接」）
# --------------------------------------------------------------------------
class TestModelRequest(CamelModel):
    model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None


class TestModelData(CamelModel):
    ok: bool
    model: str
    base_url: Optional[str] = None
    reply: str = ""


# --------------------------------------------------------------------------
# P2 智能问答
# --------------------------------------------------------------------------
class ChatMessageItem(CamelModel):
    role: Literal["user", "assistant", "system"]
    content: str


class ChatRequest(CamelModel):
    user_id: int
    session_id: Optional[int] = None
    messages: List[ChatMessageItem] = Field(default_factory=list)
    # 本次提问要用的模型；为空 = 用 .env 里的默认模型
    model: Optional[str] = None
    # 用户「设置」页配置的自有模型服务；为空 = 用 .env 里的服务
    base_url: Optional[str] = None
    api_key: Optional[str] = None


class ChatData(CamelModel):
    answer: str
    knowledge_points: List[str] = Field(default_factory=list)
    # 实际调用所用模型，前端会显示在回答下方
    model: Optional[str] = None


# --------------------------------------------------------------------------
# P3 资料问答
# --------------------------------------------------------------------------
class DocQaRequest(CamelModel):
    user_id: int
    doc_ids: List[int] = Field(default_factory=list)
    question: str
    top_k: Optional[int] = None
    # 最近对话（不含当前问题），用于多轮指代消解与改写
    history: List[ChatMessageItem] = Field(default_factory=list)
    # RAG 链路开关（默认全开；评测/消融实验会显式传入不同组合）
    use_rewrite: bool = True
    use_rerank: bool = True
    rrf_k: int = 60
    bm25_weight: float = 1.0
    vector_weight: float = 1.0
    exact_weight: float = 1.0
    model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None


class SourceItem(CamelModel):
    doc_id: int
    doc_name: str
    page: Optional[int] = None
    snippet: str
    # 以下为 RAG 溯源增强字段（旧字段不变，兼容旧调用）
    chunk_index: Optional[int] = None
    evidence_level: Optional[str] = None
    score: Optional[float] = None
    bm25: Optional[float] = None
    vector: Optional[float] = None
    rrf: Optional[float] = None
    rerank: Optional[float] = None
    heading: Optional[str] = None
    content: Optional[str] = None
    version: Optional[str] = None


class DocQaData(CamelModel):
    answer: str
    sources: List[SourceItem] = Field(default_factory=list)
    knowledge_points: List[str] = Field(default_factory=list)
    model: Optional[str] = None
    confidence: Optional[float] = None
    confidence_label: Optional[str] = None
    refused: bool = False
    citation_coverage: Optional[float] = None
    query_analysis: Optional[Dict[str, Any]] = None


# --------------------------------------------------------------------------
# P4 文档解析入库 / P5 删除向量
# --------------------------------------------------------------------------
class DocParseData(CamelModel):
    doc_id: int
    title: str
    summary: str
    knowledge_points: List[str] = Field(default_factory=list)
    chunk_count: int


class DocDeleteRequest(CamelModel):
    doc_id: Optional[int] = None
    user_id: Optional[int] = None


# --------------------------------------------------------------------------
# P6 生成练习题
# --------------------------------------------------------------------------
class ExerciseRequest(CamelModel):
    knowledge_point: str = Field(min_length=1, max_length=50)
    doc_ids: List[int] = Field(default_factory=list)
    count: Optional[int] = Field(default=5, ge=1, le=10)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    question_type: Literal["choice", "short_answer", "mixed"] = "mixed"
    model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None


class ExerciseItem(CamelModel):
    no: int
    type: Literal["choice", "short_answer"]
    question: str
    options: Optional[List[str]] = None
    answer: str
    explanation: str = ""


class ExerciseData(CamelModel):
    exercises: List[ExerciseItem] = Field(default_factory=list)


# --------------------------------------------------------------------------
# P7 生成知识点总结
# --------------------------------------------------------------------------
class SummaryRequest(CamelModel):
    knowledge_point: str = Field(min_length=1, max_length=50)
    doc_ids: List[int] = Field(default_factory=list)
    model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None


class SummaryData(CamelModel):
    summary: str
    key_points: List[str] = Field(default_factory=list)


# --------------------------------------------------------------------------
# P8 生成学习建议
# --------------------------------------------------------------------------
class AdviceRequest(CamelModel):
    weak_points: List[str] = Field(default_factory=list)
    model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None


class PlanItem(CamelModel):
    step: int
    title: str
    detail: str
    estimated_days: int


class AdviceData(CamelModel):
    advice: str
    plan: List[PlanItem] = Field(default_factory=list)


# --------------------------------------------------------------------------
# P9 知识点批量抽取
# --------------------------------------------------------------------------
class ExtractKpRequest(CamelModel):
    texts: List[str] = Field(default_factory=list)


class ExtractKpData(CamelModel):
    knowledge_points: List[str] = Field(default_factory=list)


# --------------------------------------------------------------------------
# RAG 检索调试台 / 分块预览 / 索引重建
# --------------------------------------------------------------------------
class RagDebugRequest(CamelModel):
    user_id: Optional[int] = None
    doc_ids: List[int] = Field(default_factory=list)
    query: str
    top_k: int = Field(default=6, ge=1, le=20)
    use_rewrite: bool = True
    use_rerank: bool = True
    rrf_k: int = Field(default=60, ge=1, le=1000)
    bm25_weight: float = Field(default=1.0, ge=0, le=10)
    vector_weight: float = Field(default=1.0, ge=0, le=10)
    exact_weight: float = Field(default=1.0, ge=0, le=10)
    chunk_strategy: Literal["stored", "structure", "paragraph", "fixed"] = "stored"
    chunk_size: int = Field(default=700, ge=120, le=3000)
    chunk_overlap: int = Field(default=120, ge=0, le=1000)
    model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None


class RagDebugHit(CamelModel):
    doc_id: int
    doc_name: str
    page: Optional[int] = None
    chunk_index: int
    heading: str = ""
    snippet: str
    content: str
    bm25: float = 0.0
    vector: float = 0.0
    exact: float = 0.0
    rrf: float = 0.0
    rerank: float = 0.0
    final_score: float = 0.0
    rank_bm25: Optional[int] = None
    rank_vector: Optional[int] = None
    rank_exact: Optional[int] = None
    rank_final: Optional[int] = None


class RagDebugData(CamelModel):
    query: str
    query_analysis: Dict[str, Any] = Field(default_factory=dict)
    config: Dict[str, Any] = Field(default_factory=dict)
    results: List[RagDebugHit] = Field(default_factory=list)
    timings_ms: Dict[str, float] = Field(default_factory=dict)


class ChunkPreviewRequest(CamelModel):
    doc_id: int
    strategy: Literal["stored", "structure", "paragraph", "fixed"] = "stored"
    chunk_size: int = Field(default=700, ge=120, le=3000)
    chunk_overlap: int = Field(default=120, ge=0, le=1000)


class RagReindexRequest(CamelModel):
    doc_id: int
    strategy: Literal["stored", "structure", "paragraph", "fixed"] = "stored"
    chunk_size: int = Field(default=700, ge=120, le=3000)
    chunk_overlap: int = Field(default=120, ge=0, le=1000)


class RagMetaRequest(CamelModel):
    doc_id: int
    title: Optional[str] = None
    summary: Optional[str] = None
    knowledge_points: Optional[List[str]] = None
    course: Optional[str] = None
    chapter: Optional[str] = None
    version: Optional[str] = None


# --------------------------------------------------------------------------
# 检索 / 问答评测（可一次运行多个实验配置）
# --------------------------------------------------------------------------
class EvalSample(CamelModel):
    question: str
    expected_doc_id: Optional[int] = None
    expected_keywords: List[str] = Field(default_factory=list)
    expected_answer: str = ""
    answerable: bool = True
    category: str = ""


class EvalExperiment(CamelModel):
    name: str
    use_rewrite: bool = False
    use_rerank: bool = True
    bm25_weight: float = 1.0
    vector_weight: float = 1.0
    exact_weight: float = 1.0
    use_qa: bool = False


class RagEvalRequest(CamelModel):
    user_id: Optional[int] = None
    doc_ids: List[int] = Field(default_factory=list)
    samples: List[EvalSample] = Field(default_factory=list)
    top_k: int = Field(default=10, ge=1, le=20)
    experiments: List[EvalExperiment] = Field(default_factory=list)
    model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None


class ToolEvalRequest(CamelModel):
    knowledge_point: str = Field(min_length=1, max_length=50)
    weak_points: List[str] = Field(default_factory=list)
    model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
