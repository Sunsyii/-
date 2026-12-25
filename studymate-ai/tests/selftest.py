"""P1~P9 自测脚本（契约《智能学习助手-接口文档》v2.2 第 6 节）。

用法：
    .venv\\Scripts\\python.exe tests\\selftest.py                  # 进程内直接测（推荐，快）
    .venv\\Scripts\\python.exe tests\\selftest.py --base-url http://127.0.0.1:8000   # 打真实 HTTP 服务

覆盖：正常链路 + 参数校验 + 错误文案 + P5 幂等 + P3 无文档 + 所有响应 HTTP 200。
"""
from __future__ import annotations

import argparse
import io
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, condition: bool, detail: object = "") -> bool:
    ok = bool(condition)
    RESULTS.append((name, ok, str(detail)[:160]))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"   ← {str(detail)[:160]}"))
    return ok


# --------------------------------------------------------------------------- 测试素材
def build_docx_bytes() -> bytes:
    """用 python-docx 造一份中文课程资料（多段，便于验证切块与检索）。"""
    import docx

    doc = docx.Document()
    doc.add_heading("计算机网络 第3章 传输层", level=1)
    doc.add_paragraph(
        "滑动窗口协议是传输层实现流量控制的核心机制。发送方维护一个发送窗口，"
        "窗口内的数据可以连续发送而不必等待确认，收到确认后窗口向前滑动。"
        "接收方通过通告窗口大小告诉发送方自己还能接收多少数据，从而避免接收缓冲区溢出。"
    )
    doc.add_paragraph(
        "TCP 使用滑动窗口实现流量控制与可靠传输。窗口大小的单位是字节，"
        "窗口越大，链路的吞吐量越高；但窗口过大也可能造成网络拥塞，因此 TCP 还实现了拥塞控制："
        "慢开始、拥塞避免、快重传与快恢复。"
    )
    doc.add_paragraph(
        "TCP 建立连接需要三次握手：客户端发送 SYN 报文，服务端回复 SYN+ACK，"
        "客户端再发送 ACK 确认。三次握手的目的是同步双方的初始序列号并确认双方收发能力正常。"
        "断开连接需要四次挥手，因为 TCP 是全双工协议，双方都需要单独关闭自己的发送方向。"
    )
    doc.add_paragraph(
        "超时重传是 TCP 保证可靠性的重要手段：发送方为每个已发送的报文段设置计时器，"
        "如果在超时时间内没有收到确认，就重传该报文段。往返时间 RTT 的加权平均值"
        "用于自适应计算超时重传时间 RTO。"
    )
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "机制"
    table.cell(0, 1).text = "作用"
    table.cell(1, 0).text = "滑动窗口"
    table.cell(1, 1).text = "流量控制"
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def build_pdf_bytes() -> bytes:
    """用 pypdf 造一份带文本的英文 PDF（验证 page 字段与 PDF 解析链路）。"""
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()

    def add_text_page(lines: list[str]) -> None:
        page = writer.add_blank_page(width=612, height=792)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})}
        )
        content = "BT /F1 12 Tf 60 740 Td 16 TL\n"
        for line in lines:
            content += f"({line}) Tj T*\n"
        content += "ET"
        stream = DecodedStreamObject()
        stream.set_data(content.encode("latin-1", "replace"))
        page[NameObject("/Contents")] = writer._add_object(stream)

    add_text_page(
        [
            "Chapter 3 Transport Layer",
            "The sliding window protocol allows a sender to transmit multiple frames",
            "before receiving an acknowledgement. The window slides forward when ACKs arrive.",
        ]
    )
    add_text_page(
        [
            "TCP three-way handshake: SYN, SYN+ACK, ACK.",
            "Congestion control includes slow start, congestion avoidance and fast recovery.",
        ]
    )
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


# --------------------------------------------------------------------------- 客户端
class LocalClient:
    """进程内调用（TestClient），不需要先起服务。"""

    def __init__(self) -> None:
        from fastapi.testclient import TestClient

        from app.main import app

        self._stack = TestClient(app)
        self._stack.__enter__()

    def close(self) -> None:
        self._stack.__exit__(None, None, None)

    def get(self, url, **kw):
        resp = self._stack.get(url, **kw)
        return resp.status_code, _json(resp)

    def post(self, url, **kw):
        resp = self._stack.post(url, **kw)
        return resp.status_code, _json(resp)


class HttpLiveClient:
    """打真实 HTTP 服务（验证 uvicorn + multipart 真实链路）。"""

    def __init__(self, base_url: str) -> None:
        import requests

        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()

    def close(self) -> None:
        self.session.close()

    def _call(self, method: str, url: str, **kw):
        resp = self.session.request(method, self.base_url + url, timeout=300, **kw)
        return resp.status_code, _json(resp)

    def get(self, url, **kw):
        return self._call("GET", url, **kw)

    def post(self, url, **kw):
        return self._call("POST", url, **kw)


def _json(resp):
    try:
        return resp.json()
    except Exception:
        return {"_raw": resp.text[:200]}


# --------------------------------------------------------------------------- 用例
def run_tests(api, skip_llm: bool) -> None:
    print("\n== P1 健康检查 ==")
    status, body = api.get("/health")
    check(
        "P1 GET /health → HTTP200 + code1 + status=UP",
        status == 200 and body.get("code") == 1 and body.get("data", {}).get("status") == "UP",
        body,
    )
    check("P1 返回模型与向量库信息", "model" in (body.get("data") or {}) and "vectorDb" in (body.get("data") or {}), body)

    print("\n== 通用约定 ==")
    status, body = api.get("/no-such-path")
    check("未知路径也是 HTTP200 + code0", status == 200 and body.get("code") == 0, (status, body))

    print("\n== P2 智能问答 ==")
    status, body = api.post("/ai/chat", json={"userId": 1, "sessionId": 1, "messages": []})
    check("P2 空 messages → code0 参数不合法", status == 200 and body.get("code") == 0 and body.get("msg") == "参数不合法", (status, body))

    status, body = api.post(
        "/ai/chat",
        json={"userId": 1, "sessionId": 1, "messages": [{"role": "user", "content": "什么是 TCP？"}, {"role": "assistant", "content": "TCP 是面向连接的协议"}]},
    )
    check("P2 最后一条不是用户提问 → code0 参数不合法", status == 200 and body.get("code") == 0, (status, body))

    if not skip_llm:
        started = time.time()
        status, body = api.post(
            "/ai/chat",
            json={
                "userId": 1,
                "sessionId": 101,
                "messages": [
                    {"role": "user", "content": "什么是 TCP？"},
                    {"role": "assistant", "content": "TCP 是面向连接的传输层协议。"},
                    {"role": "user", "content": "那三次握手呢？"},
                ],
            },
        )
        data = body.get("data") or {}
        points = data.get("knowledgePoints")
        check(
            f"P2 正常问答（{time.time() - started:.1f}s）",
            status == 200 and body.get("code") == 1 and bool(data.get("answer")) and isinstance(points, list)
            and len(points) <= 5 and all(isinstance(p, str) and len(p) <= 50 for p in points),
            body,
        )
        print(f"        answer 前 60 字：{str(data.get('answer'))[:60]!r}")
        print(f"        knowledgePoints：{points}")

    print("\n== P4 文档解析入库 ==")
    docx_name = "计算机网络-第3章.docx"
    status, body = api.post(
        "/doc/parse",
        params={"docId": 9001, "userId": 1},
        files={"file": (docx_name, build_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    data = body.get("data") or {}
    check(
        "P4 DOCX 解析入库 → code1 + 5 个字段",
        status == 200 and body.get("code") == 1 and data.get("docId") == 9001 and data.get("chunkCount", 0) >= 1
        and bool(data.get("summary")) and isinstance(data.get("knowledgePoints"), list) and bool(data.get("title")),
        body,
    )
    check("P4 summary ≤300 字", len(str(data.get("summary") or "")) <= 300, len(str(data.get("summary") or "")))
    print(f"        title={data.get('title')!r} chunkCount={data.get('chunkCount')} kp={data.get('knowledgePoints')}")

    status, body = api.post(
        "/doc/parse",
        params={"docId": 9002, "userId": 1},
        files={"file": ("transport-layer.pdf", build_pdf_bytes(), "application/pdf")},
    )
    data_pdf = body.get("data") or {}
    check(
        "P4 PDF 解析入库 → code1 + chunkCount≥1",
        status == 200 and body.get("code") == 1 and data_pdf.get("chunkCount", 0) >= 1,
        body,
    )

    status, body = api.post(
        "/doc/parse",
        params={"docId": 9003, "userId": 1},
        files={"file": ("note.txt", b"hello txt", "text/plain")},
    )
    check(
        "P4 不支持的类型 → code0 msg=文档解析失败，请更换文件后重试",
        status == 200 and body.get("code") == 0 and body.get("msg") == "文档解析失败，请更换文件后重试",
        (status, body),
    )

    status, body = api.post(
        "/doc/parse",
        files={"file": ("no-docid.pdf", build_pdf_bytes(), "application/pdf")},
    )
    check("P4 缺 docId → code0 参数不合法", status == 200 and body.get("code") == 0 and body.get("msg") == "参数不合法", (status, body))

    print("\n== P3 资料问答（RAG）==")
    status, body = api.post("/ai/qa-docs", json={"userId": 1, "docIds": [999999], "question": "滑动窗口是什么？"})
    check("P3 未入库的 docId → code0 文档不存在", status == 200 and body.get("code") == 0 and body.get("msg") == "文档不存在", (status, body))

    status, body = api.post("/ai/qa-docs", json={"userId": 1, "docIds": [], "question": "滑动窗口是什么？"})
    check("P3 docIds 为空 → code0 参数不合法", status == 200 and body.get("code") == 0, (status, body))

    if not skip_llm:
        started = time.time()
        status, body = api.post(
            "/ai/qa-docs",
            json={"userId": 1, "docIds": [9001, 9002], "question": "滑动窗口协议有什么作用？", "topK": 4},
        )
        data = body.get("data") or {}
        sources = data.get("sources") or []
        check(
            f"P3 正常问答带来源（{time.time() - started:.1f}s）",
            status == 200 and body.get("code") == 1 and bool(data.get("answer")) and len(sources) >= 1,
            body,
        )
        if sources:
            first = sources[0]
            check(
                "P3 sources 字段齐全（docId/docName/page/snippet≤200）",
                {"docId", "docName", "page", "snippet"} <= set(first) and len(str(first["snippet"])) <= 201,
                first,
            )
            print(f"        sources[0]={ {k: (str(v)[:40]) for k, v in first.items()} }")
        check("P3 knowledgePoints ≤5 个", isinstance(data.get("knowledgePoints"), list) and len(data.get("knowledgePoints")) <= 5, data.get("knowledgePoints"))

        status, body = api.post("/ai/qa-docs", json={"userId": 1, "docIds": [9001], "question": "三次握手的过程？", "topK": 2})
        sources = (body.get("data") or {}).get("sources") or []
        check("P3 topK=2 → sources ≤2", body.get("code") == 1 and len(sources) <= 2, sources)

    print("\n== P5 删除文档向量（幂等）==")
    status, body = api.post("/doc/delete", json={"docId": 9001, "userId": 1})
    check("P5 删除已存在文档 → code1 data=null", status == 200 and body.get("code") == 1 and body.get("data") is None, body)
    status, body = api.post("/doc/delete", json={"docId": 9001, "userId": 1})
    check("P5 再删一次（幂等）→ code1", status == 200 and body.get("code") == 1, body)
    status, body = api.post("/doc/delete", json={"docId": 999999, "userId": 1})
    check("P5 删除不存在的 docId → code1（幂等）", status == 200 and body.get("code") == 1, body)
    status, body = api.post("/doc/delete", json={"userId": 1})
    check("P5 缺 docId → code0 参数不合法", status == 200 and body.get("code") == 0, body)

    status, body = api.post("/ai/qa-docs", json={"userId": 1, "docIds": [9001], "question": "滑动窗口是什么？"})
    check("P5 删除后该文档不可再问答", status == 200 and body.get("code") == 0 and body.get("msg") == "文档不存在", body)

    print("\n== P6 生成练习题 ==")
    status, body = api.post("/generate/exercise", json={"knowledgePoint": "TCP 三次握手", "count": 99, "difficulty": "medium", "questionType": "mixed"})
    check("P6 count 越界 → code0 参数不合法", status == 200 and body.get("code") == 0, body)
    status, body = api.post("/generate/exercise", json={"knowledgePoint": "TCP 三次握手", "count": 3, "difficulty": "impossible", "questionType": "mixed"})
    check("P6 difficulty 非法 → code0 参数不合法", status == 200 and body.get("code") == 0, body)

    if not skip_llm:
        started = time.time()
        status, body = api.post(
            "/generate/exercise",
            json={"knowledgePoint": "TCP 三次握手", "count": 3, "difficulty": "medium", "questionType": "mixed"},
        )
        exercises = (body.get("data") or {}).get("exercises") or []
        valid = all(
            isinstance(item.get("no"), int) and item.get("type") in ("choice", "short_answer")
            and isinstance(item.get("question"), str) and item.get("question")
            and (item.get("options") is None or isinstance(item.get("options"), list))
            for item in exercises
        )
        check(
            f"P6 生成练习题（{time.time() - started:.1f}s）",
            status == 200 and body.get("code") == 1 and 1 <= len(exercises) <= 3 and valid
            and [item["no"] for item in exercises] == list(range(1, len(exercises) + 1)),
            body,
        )
        for item in exercises[:2]:
            print(f"        no={item['no']} type={item['type']} q={str(item['question'])[:40]!r} options={len(item.get('options') or [])}")

    print("\n== P7 生成知识点总结 ==")
    status, body = api.post("/generate/summary", json={"knowledgePoint": ""})
    check("P7 空知识点 → code0 参数不合法", status == 200 and body.get("code") == 0, body)
    if not skip_llm:
        started = time.time()
        status, body = api.post("/generate/summary", json={"knowledgePoint": "滑动窗口"})
        data = body.get("data") or {}
        check(
            f"P7 生成总结（{time.time() - started:.1f}s）",
            status == 200 and body.get("code") == 1 and bool(data.get("summary")) and isinstance(data.get("keyPoints"), list),
            body,
        )
        print(f"        keyPoints={data.get('keyPoints')}")

    print("\n== P8 生成学习建议 ==")
    status, body = api.post("/generate/advice", json={"weakPoints": []})
    check("P8 空 weakPoints → code0 参数不合法", status == 200 and body.get("code") == 0, body)
    if not skip_llm:
        started = time.time()
        status, body = api.post("/generate/advice", json={"weakPoints": ["滑动窗口", "子网划分"]})
        data = body.get("data") or {}
        plan = data.get("plan") or []
        check(
            f"P8 生成学习建议（{time.time() - started:.1f}s）",
            status == 200 and body.get("code") == 1 and bool(data.get("advice")) and len(plan) >= 1
            and [item.get("step") for item in plan] == list(range(1, len(plan) + 1)),
            body,
        )
        for item in plan[:2]:
            print(f"        step={item.get('step')} title={item.get('title')!r} days={item.get('estimatedDays')}")

    print("\n== P9 知识点批量抽取 ==")
    status, body = api.post("/analytics/extract-kp", json={"texts": []})
    check("P9 空 texts → code0 参数不合法", status == 200 and body.get("code") == 0, body)
    status, body = api.post("/analytics/extract-kp", json={"texts": ["x"] * 101})
    check("P9 texts 超过 100 条 → code0 参数不合法", status == 200 and body.get("code") == 0, body)
    if not skip_llm:
        started = time.time()
        status, body = api.post(
            "/analytics/extract-kp",
            json={"texts": ["TCP 三次握手的流程是什么？", "子网划分怎么计算？", "滑动窗口如何实现流量控制？"]},
        )
        points = (body.get("data") or {}).get("knowledgePoints")
        check(
            f"P9 批量抽取（{time.time() - started:.1f}s）",
            status == 200 and body.get("code") == 1 and isinstance(points, list) and len(points) <= 50
            and all(isinstance(p, str) and len(p) <= 50 for p in points),
            body,
        )
        print(f"        knowledgePoints={points}")

    print("\n== 清理测试数据 ==")
    api.post("/doc/delete", json={"docId": 9002, "userId": 1})
    api.post("/doc/delete", json={"docId": 9003, "userId": 1})
    print("        已删除 9001 / 9002 / 9003")


def main() -> int:
    parser = argparse.ArgumentParser(description="智学伴 Python 服务 P1~P9 自测")
    parser.add_argument("--base-url", default="", help="打真实 HTTP 服务，例如 http://127.0.0.1:8000")
    parser.add_argument("--skip-llm", action="store_true", help="跳过需要真实调用大模型的用例")
    args = parser.parse_args()

    api = HttpLiveClient(args.base_url) if args.base_url else LocalClient()
    print(f"自测开始（{'真实 HTTP ' + args.base_url if args.base_url else '进程内 TestClient'}）")
    started = time.time()
    try:
        run_tests(api, args.skip_llm)
    finally:
        api.close()

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failed = [(name, detail) for name, ok, detail in RESULTS if not ok]
    print("\n" + "=" * 72)
    print(f"共 {len(RESULTS)} 项，通过 {passed}，失败 {len(failed)}，耗时 {time.time() - started:.1f}s")
    for name, detail in failed:
        print(f"  FAIL {name}  ← {detail}")
    print("=" * 72)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
