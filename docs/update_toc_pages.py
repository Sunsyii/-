# -*- coding: utf-8 -*-
"""从首轮 PDF 中定位各章起始页，写出 toc_pages_use.json / toc_pages_tech.json。"""
from __future__ import annotations

import json
import re
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent

HEADINGS = {
    "use": [
        "1  文档说明",
        "2  运行、登录与界面总览",
        "3  学生端：智能问答",
        "4  学生端：我的资料库",
        "5  学生端：学习工具",
        "6  学习分析与账号设置",
        "7  模型设置",
        "8  检索调试台",
        "9  评测与实验",
        "10  管理员：反馈运营",
        "11  日常运维与故障排查",
        "12  演示路线与常见问题",
        "13  学习社区：提问、回答与资料分享",
        "14  个人主页与默认数据库纠错",
        "附录 A  页面与路由速查",
        "附录 B  术语表",
    ],
    "tech": [
        "1  概述",
        "2  总体架构",
        "3  运行环境与部署",
        "4  前端设计",
        "5  后端设计",
        "6  数据模型",
        "7  RAG 核心设计与算法",
        "8  学习闭环与业务模块",
        "9  安全、性能与可靠性",
        "10  测试与质量保证",
        "11  运维与故障排查",
        "12  总结与后续工作",
        "附录 A  关键文件索引",
        "附录 B  配置与命令速查",
    ],
}
FILES = {"use": "智学伴StudyMate-使用说明.pdf", "tech": "智学伴StudyMate-技术文档.pdf"}


def norm(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


for key, headings in HEADINGS.items():
    reader = PdfReader(ROOT / FILES[key])
    pages_norm = [norm(p.extract_text() or "") for p in reader.pages]
    mapping = {}
    print(key, "pages", len(pages_norm))
    for heading in headings:
        needle = norm(heading)
        found = None
        for idx, page in enumerate(pages_norm):
            # 目录页通常同时包含多个章节标题，跳过
            if sum(1 for h in headings if norm(h) in page) >= 4:
                continue
            if needle in page:
                found = idx + 1
                break
        mapping[heading] = found
        print(f"  {heading}: {found}")
    missing = [k for k, v in mapping.items() if v is None]
    if missing:
        raise SystemExit("missing headings: " + repr(missing))
    out = ROOT / f"toc_pages_{key}.json"
    out.write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    print("wrote", out)
