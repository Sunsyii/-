"""真实 HTTP 冒烟测试：验证 uvicorn + multipart + 编码 + 耗时（模拟 Java Feign 的调用形态）。"""
from __future__ import annotations

import io
import sys
import time
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8000"
ROOT = Path(__file__).resolve().parent.parent


def show(label, resp, *, raw=False):
    ctype = resp.headers.get("content-type")
    if raw:
        print(f"{label}: HTTP {resp.status_code} | {ctype} | 原始前 80 字节={resp.content[:80]!r}")
    else:
        print(f"{label}: HTTP {resp.status_code} | {ctype} | {resp.text[:220]}")


# 1) 健康检查（顺带验证中文编码）
r = requests.get(f"{BASE}/health", timeout=20)
show("P1 /health", r, raw=True)
assert r.status_code == 200 and r.json()["code"] == 1
assert r.json()["msg"] == "成功", f"中文编码异常：{r.json()!r}"
assert "charset=utf-8" in r.headers.get("content-type", "").lower()

# 2) P4 真实 multipart（curl 形态：query 参数 + form-data 文件）
docx = ROOT / "data" / "tmp" / "smoke.docx"
docx.parent.mkdir(parents=True, exist_ok=True)
import docx as docx_lib

document = docx_lib.Document()
document.add_heading("操作系统 第4章 进程与线程", level=1)
document.add_paragraph(
    "进程是资源分配的基本单位，线程是 CPU 调度的基本单位。同一进程内的多个线程共享该进程的地址空间，"
    "因此线程间通信开销小，但需要额外的同步机制来避免竞态条件。互斥锁、信号量、条件变量是常见的同步原语。"
)
document.add_paragraph(
    "进程调度算法包括先来先服务、短作业优先、时间片轮转、多级反馈队列。时间片轮转通过周期性地剥夺 CPU "
    "实现公平性，多级反馈队列则兼顾了短作业的响应时间与长作业的吞吐量。"
)
document.add_paragraph(
    "死锁产生的四个必要条件是互斥、占有并等待、不可抢占和循环等待。破坏其中任意一个条件即可预防死锁；"
    "银行家算法属于死锁避免策略，通过安全性检查决定是否分配资源。"
)
document.save(str(docx))

with open(docx, "rb") as fp:
    payload = fp.read()

started = time.time()
r = requests.post(
    f"{BASE}/doc/parse",
    params={"docId": 9100, "userId": 1},
    files={"file": ("操作系统-第4章.docx", payload,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    timeout=180,
)
show(f"P4 /doc/parse（{time.time() - started:.1f}s）", r)
body = r.json()
assert r.status_code == 200 and body["code"] == 1, body
print("   data:", {k: (str(v)[:60]) for k, v in body["data"].items()})

# 3) P3 RAG
started = time.time()
r = requests.post(
    f"{BASE}/ai/qa-docs",
    json={"userId": 1, "docIds": [9100], "question": "死锁的四个必要条件是什么？", "topK": 3},
    timeout=180,
)
show(f"P3 /ai/qa-docs（{time.time() - started:.1f}s）", r)
body = r.json()
assert r.status_code == 200 and body["code"] == 1, body
print("   answer:", str(body["data"]["answer"])[:160].replace("\n", " "))
print("   sources:", [{k: str(v)[:30] for k, v in s.items()} for s in body["data"]["sources"]])

# 4) P2 普通问答
started = time.time()
r = requests.post(
    f"{BASE}/ai/chat",
    json={"userId": 1, "sessionId": 5001,
          "messages": [{"role": "user", "content": "进程和线程的区别是什么？"}]},
    timeout=180,
)
show(f"P2 /ai/chat（{time.time() - started:.1f}s）", r)
assert r.status_code == 200 and r.json()["code"] == 1

# 5) P6 出题（真实 HTTP + Java 期望的数据结构）
started = time.time()
r = requests.post(
    f"{BASE}/generate/exercise",
    json={"knowledgePoint": "死锁", "count": 2, "difficulty": "easy", "questionType": "choice"},
    timeout=180,
)
show(f"P6 /generate/exercise（{time.time() - started:.1f}s）", r)
body = r.json()
assert r.status_code == 200 and body["code"] == 1, body
assert isinstance(body["data"].get("exercises"), list), body
print("   exercises:", [{k: str(v)[:35] for k, v in item.items()} for item in body["data"]["exercises"]])

# 6) P5 幂等删除
for _ in range(2):
    r = requests.post(f"{BASE}/doc/delete", json={"docId": 9100, "userId": 1}, timeout=30)
    show("P5 /doc/delete", r)
    assert r.status_code == 200 and r.json()["code"] == 1

# 7) 删除后 P3 应报“文档不存在”
r = requests.post(f"{BASE}/ai/qa-docs", json={"userId": 1, "docIds": [9100], "question": "死锁"}, timeout=30)
show("P3 删除后", r)
assert r.status_code == 200 and r.json()["code"] == 0 and r.json()["msg"] == "文档不存在"

docx.unlink(missing_ok=True)
print("\n真实 HTTP 冒烟测试全部通过 ✅")
