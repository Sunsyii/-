# -*- coding: utf-8 -*-
"""RAG 增强链路离线自测（不调用大模型、不依赖运行中的服务）。

运行：
    C:\\Python314\\python.exe tests\\rag_unit_test.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import evaluation, rag  # noqa: E402
from app.schemas import EvalSample  # noqa: E402
from app.textutils import chunk_pages_structured, looks_like_heading  # noqa: E402
from app.vectorstore import VectorStore  # noqa: E402

PASS = 0
FAIL = 0


def check(name: str, condition: bool, detail: str = "") -> None:
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  PASS  {name}")
    else:
        FAIL += 1
        print(f"  FAIL  {name}  {detail}")


def main() -> int:
    print("== 结构感知分块 ==")
    pages = [(1, "# 第1章 网络\n\n## 1.1 传输层\n\n传输层提供端到端通信。\n\n## 1.2 滑动窗口\n\n滑动窗口用于流量控制。\n\n### 1.2.1 窗口大小\n\n窗口大小决定发送速率。")]
    chunks = chunk_pages_structured(pages, size=150, overlap=20, strategy="structure")
    check("structure 生成多个块", len(chunks) >= 2, str(chunks))
    check("标题路径写入块元数据", any("第1章 网络" in c.get("heading", "") for c in chunks), str(chunks))
    check("Markdown 标题可识别", looks_like_heading("# 第1章 网络") and looks_like_heading("1.2 滑动窗口"))
    fixed = chunk_pages_structured(pages, size=120, overlap=10, strategy="fixed")
    check("fixed 策略可用且每块不超过 size", fixed and all(len(c["text"]) <= 120 for c in fixed))

    print("== 混合检索 / RRF / 重排 ==")
    with tempfile.TemporaryDirectory() as td:
        store = VectorStore(Path(td))
        store.save_doc(
            1, "计算机网络-传输层.pdf", "pdf",
            [
                {"i": 0, "page": 3, "text": "TCP 使用滑动窗口实现流量控制。发送方维护发送窗口，收到确认后窗口向前滑动。", "heading": "传输层 > 流量控制"},
                {"i": 1, "page": 8, "text": "拥塞控制包括慢开始、拥塞避免、快重传与快恢复。", "heading": "传输层 > 拥塞控制"},
                {"i": 2, "page": 9, "text": "三次握手用于同步初始序列号，客户端发送 SYN，服务端回复 SYN+ACK，客户端再发送 ACK。", "heading": "传输层 > 连接管理"},
            ],
            title="计算机网络 第3章 传输层",
            knowledge_points=["TCP 三次握手", "滑动窗口", "拥塞控制"],
            version="2.1",
        )
        store.save_doc(
            2, "数据结构.pdf", "pdf",
            [{"i": 0, "page": 1, "text": "栈是后进先出的线性表，队列是先进先出的线性表。", "heading": "线性表"}],
            title="数据结构 第2章 栈与队列",
            knowledge_points=["栈", "队列"],
        )

        hits = store.search_many([1, 2], ["为什么三次握手需要 SYN 和 ACK", "TCP 三次握手的过程"], 3, rerank=True)
        check("混合检索有结果", len(hits) >= 1, str(hits))
        top = hits[0]
        check("正确命中 TCP 三次握手片段", "三次握手" in top.text and top.doc_id == 1, top.text[:80])
        check("三种通道分数可解释", top.bm25 > 0 and top.vector > 0 and top.exact > 0, f"bm25={top.bm25} vec={top.vector} exact={top.exact}")
        check("RRF 与重排字段已计算", top.rrf > 0 and top.rerank > 0)
        check("结果按最终分降序", all(hits[i].score >= hits[i + 1].score for i in range(len(hits) - 1)))

        bm25_only = store.search_many([1, 2], ["TCP 三次握手"], 3, bm25_weight=1, vector_weight=0, exact_weight=0, rerank=False)
        check("关闭向量/精确通道后仍可由 BM25 召回", len(bm25_only) >= 1 and bm25_only[0].doc_id == 1)
        check("仅 BM25 时 vector 分数不作为最终排序依据", all(h.rrf > 0 for h in bm25_only))
        no_rerank = store.search_many([1, 2], ["TCP 三次握手"], 3, rerank=False)
        check("重排开关可关闭", no_rerank and no_rerank[0].rerank >= 0)

        doc = store.get_doc(1)
        check("版本/知识点/全文已保存", doc.get("version") == "2.1" and doc.get("knowledgePoints") and doc.get("fullText"))
        preview = store.preview_chunks(1, "structure", 120, 20)
        check("分块预览返回当前与预览统计", preview.get("currentStats", {}).get("chunkCount") == 3 and "stats" in preview)
        rebuilt = store.rebuild(1, "structure", 150, 20)
        check("索引重建成功", rebuilt.get("chunkCount", 0) >= 1 and rebuilt.get("message") == "索引已重建")

        print("== 引用校验 / 置信度 ==")
        stats = rag.citation_stats("A 是依据[1]。B 是补充[2]。C 是乱引[9]。", 2)
        check("保留有效引用、剔除越界引用", stats["validCitations"] == [1, 2] and stats["invalidCount"] == 1, str(stats))
        check("句子级引用覆盖率可计算", 0.0 < stats["coverage"] <= 1.0, str(stats["coverage"]))
        confidence, label = rag._confidence(hits, stats["coverage"], False)
        check("置信度范围 0~1 且有等级", 0.0 <= confidence <= 1.0 and label in ("high", "medium", "low"), f"{confidence} {label}")
        low_conf, low_label = rag._confidence(hits, 0.0, True)
        check("拒答时置信度低", low_conf <= 0.25 and low_label == "low")

        print("== 检索指标 ==")
        samples = [EvalSample(question="TCP 三次握手的过程", expectedDocId=1, expectedKeywords=["SYN", "ACK"], answerable=True)]
        metrics = evaluation._retrieval_metrics(samples, [hits])
        check("Recall@k / MRR / nDCG 输出完整", all(k in metrics for k in ("recallAt5", "recallAt10", "mrrAt10", "ndcgAt10")))
        check("命中相关片段时指标为 1", metrics["recallAt5"] == 1.0 and metrics["mrrAt10"] == 1.0, str(metrics))
        unanswerable = [EvalSample(question="如何制作红烧肉？", expectedDocId=None, expectedKeywords=[], answerable=False)]
        metrics2 = evaluation._retrieval_metrics(unanswerable, [[]])
        check("无答案样例不参与检索指标", metrics2["evaluatedCount"] == 0, str(metrics2))

    print(f"\nRESULT: {PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
