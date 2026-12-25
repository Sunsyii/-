# -*- coding: utf-8 -*-
"""生成《智学伴》技术文档所需的架构图与 RAG 流程图（不依赖外部绘图库，仅 Pillow）。"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "images"
OUT.mkdir(parents=True, exist_ok=True)

FONT_REGULAR = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

BG = "#F8F9FE"
TEXT = "#232946"
MUTED = "#697089"
LINE = "#DDE1F2"
WHITE = "#FFFFFF"
VIOLET = "#4F46E5"
VIOLET_DARK = "#3730A3"
VIOLET_SOFT = "#EEF2FF"
BLUE = "#0284C7"
BLUE_SOFT = "#E0F2FE"
GREEN = "#047857"
GREEN_SOFT = "#ECFDF5"
AMBER = "#B45309"
AMBER_SOFT = "#FFF7ED"
SHADOW = "#E9ECF7"


def font(size: int, bold: bool = False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size, index=0)


def text_width(draw: ImageDraw.ImageDraw, text: str, fnt) -> float:
    return draw.textlength(text, font=fnt)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_width: int):
    lines = []
    for raw_line in str(text).split("\n"):
        if not raw_line:
            lines.append("")
            continue
        current = ""
        for ch in raw_line:
            if not current:
                current = ch
                continue
            if text_width(draw, current + ch, fnt) <= max_width:
                current += ch
            else:
                lines.append(current)
                current = ch
        if current:
            lines.append(current)
    return lines


def draw_text(draw: ImageDraw.ImageDraw, xy, text: str, font, fill=TEXT, max_width=None,
              line_gap=8, align="left", anchor=None):
    x, y = xy
    lines = wrap(draw, text, font, max_width) if max_width else str(text).split("\n")
    for line in lines:
        if anchor:
            draw.text((x, y), line, font=font, fill=fill, anchor=anchor)
            y += font.size + line_gap
        elif align == "center":
            w = text_width(draw, line, font)
            draw.text((x - w / 2, y), line, font=font, fill=fill)
            y += font.size + line_gap
        else:
            draw.text((x, y), line, font=font, fill=fill)
            y += font.size + line_gap
    return y


def box(draw: ImageDraw.ImageDraw, xy, fill=WHITE, outline=LINE, radius=24, width=3, shadow=True):
    x1, y1, x2, y2 = xy
    if shadow:
        draw.rounded_rectangle((x1 + 7, y1 + 9, x2 + 7, y2 + 9), radius=radius, fill=SHADOW)
    draw.rounded_rectangle((x1, y1, x2, y2), radius=radius, fill=fill, outline=outline, width=width)


def header_box(draw: ImageDraw.ImageDraw, xy, title: str, subtitle: str, accent=VIOLET, light=VIOLET_SOFT,
               title_size=34, sub_size=22):
    x1, y1, x2, y2 = xy
    box(draw, xy, fill=WHITE, outline=LINE)
    # header band: draw rounded top corners by layering a rounded rect then a plain rect
    band_h = 98 if subtitle else 76
    draw.rounded_rectangle((x1, y1, x2, y1 + band_h), radius=24, fill=light)
    draw.rectangle((x1, y1 + band_h - 24, x2, y1 + band_h), fill=light)
    draw.rounded_rectangle((x1, y1, x2, y2), radius=24, outline=LINE, width=3)
    draw.text((x1 + 26, y1 + 20), title, font=font(title_size, True), fill=accent)
    if subtitle:
        draw.text((x1 + 26, y1 + 60), subtitle, font=font(sub_size), fill=MUTED)
    return y1 + band_h


def arrow(draw: ImageDraw.ImageDraw, p1, p2, color=VIOLET, width=5, double=False, head=18):
    x1, y1 = p1
    x2, y2 = p2
    draw.line((x1, y1, x2, y2), fill=color, width=width)
    angle = math.atan2(y2 - y1, x2 - x1)

    def head_at(x, y, direction):
        pts = []
        for delta in (math.pi, math.pi / 2, -math.pi / 2):
            pts.append((x + head * math.cos(direction + delta), y + head * math.sin(direction + delta)))
        draw.polygon(pts, fill=color)

    head_at(x2, y2, angle)
    if double:
        head_at(x1, y1, angle + math.pi)


def label_pill(draw: ImageDraw.ImageDraw, center, text: str, fill="#FFFFFF", color=VIOLET_DARK, size=21):
    w = text_width(draw, text, font(size)) + 24
    h = size + 16
    cx, cy = center
    draw.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), radius=h / 2,
                           fill=fill, outline="#D6D9F2", width=2)
    draw.text((cx, cy), text, font=font(size), fill=color, anchor="mm")


# ---------------------------------------------------------------------------
# 图 1：系统总体架构
# ---------------------------------------------------------------------------
def draw_architecture():
    W, H = 2500, 1420
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    draw.text((70, 44), "智学伴 StudyMate · 系统总体架构", font=font(56, True), fill="#1E1B4B")
    draw.text((74, 116), "浏览器只访问 Java 业务后端；所有大模型调用与检索能力由 Python AI 服务统一承担",
              font=font(27), fill=MUTED)

    # --- 浏览器 ---
    browser_xy = (70, 205, 430, 1070)
    top = header_box(draw, browser_xy, "浏览器", "Vue 3 单页应用", accent=VIOLET, light=VIOLET_SOFT, title_size=35, sub_size=24)
    bx1, _, bx2, by2 = browser_xy
    draw.rounded_rectangle((bx1 + 24, top + 24, bx2 - 24, top + 68), radius=14, fill=VIOLET)
    draw.text(((bx1 + bx2) / 2, top + 46), "学生端", font=font(26, True), fill=WHITE, anchor="mm")
    y = top + 85
    y = draw_text(draw, (bx1 + 28, y), "智能问答 · 我的资料库\n学习工具 · 学习分析\n个人中心 · 模型设置", font=font(24), fill=TEXT, max_width=305, line_gap=10)
    y += 24
    draw.rounded_rectangle((bx1 + 24, y, bx2 - 24, y + 46), radius=14, fill="#EDE9FE")
    draw.text(((bx1 + bx2) / 2, y + 23), "管理端", font=font(26, True), fill="#6D28D9", anchor="mm")
    y += 64
    y = draw_text(draw, (bx1 + 28, y), "检索调试台 · 评测与实验\n反馈运营（管理员）", font=font(24), fill=TEXT, max_width=305, line_gap=10)
    draw.line((bx1 + 24, by2 - 180, bx2 - 24, by2 - 180), fill="#E5E7F5", width=2)
    draw_text(draw, (bx1 + 28, by2 - 154), "Vue Router · Axios · ECharts\nDOMPurify · 响应式布局",
              font=font(21), fill=MUTED, max_width=305, line_gap=7)

    # --- Java 业务后端 ---
    java_xy = (520, 205, 1170, 1070)
    top = header_box(draw, java_xy, "Spring Boot 业务后端 :8080", "Java 21 · MyBatis · JWT · 69 个前端接口",
                     accent=VIOLET, light=VIOLET_SOFT, title_size=33, sub_size=22)
    jx1, _, jx2, jy2 = java_xy
    modules = [
        ("用户与权限", "注册/登录/资料/头像\n角色 USER / ADMIN"),
        ("问答与会话", "多轮会话、消息、模型清单\nRAG 结果落库与历史回放"),
        ("资料与知识库", "上传、解析、元数据\n分块预览、重建、收藏"),
        ("学习工具与记录", "出题、总结、建议\n掌握反馈、生成记录"),
        ("学情分析", "总览、提问趋势\n高频 / 薄弱知识点"),
        ("反馈·评测·管理", "badcase、反馈统计\n评测集、检索调试、系统"),
    ]
    mw = 282
    mh = 172
    gx, gy = 22, 18
    mx0, my0 = jx1 + 24, top + 24
    for idx, (title, detail) in enumerate(modules):
        col = idx % 2
        row = idx // 2
        x1 = mx0 + col * (mw + gx)
        y1 = my0 + row * (mh + gy)
        draw.rounded_rectangle((x1, y1, x1 + mw, y1 + mh), radius=18, fill="#FAFBFF", outline="#DDE2F5", width=2)
        draw.ellipse((x1 + 16, y1 + 18, x1 + 30, y1 + 32), fill=VIOLET)
        draw.text((x1 + 40, y1 + 13), title, font=font(25, True), fill=VIOLET_DARK)
        draw_text(draw, (x1 + 18, y1 + 58), detail, font=font(21), fill=MUTED, max_width=mw - 36, line_gap=7)
    draw.line((jx1 + 24, jy2 - 148, jx2 - 24, jy2 - 148), fill="#E5E7F5", width=2)
    draw_text(draw, (jx1 + 28, jy2 - 126), "JWT 拦截器 · 统一响应信封 {code,msg,data}\n参数校验 · 越权校验 · OpenFeign 调用 Python",
              font=font(21), fill=MUTED, max_width=jx2 - jx1 - 56, line_gap=6)

    # --- Python AI 服务 ---
    py_xy = (1240, 205, 2420, 710)
    top = header_box(draw, py_xy, "FastAPI AI 服务 :8000", "Python 3 · 查询理解 · 检索增强 · 内容生成 · 评测",
                     accent=BLUE, light=BLUE_SOFT, title_size=34, sub_size=23)
    px1, _, px2, py2 = py_xy
    services = [
        ("文档解析", "PDF / DOCX / DOC\n结构感知分块"),
        ("查询理解", "改写 · 意图 · 关键词\n多轮指代消解"),
        ("混合检索", "BM25 · 向量余弦\n标题/知识点精确匹配"),
        ("融合与重排", "RRF 加权融合\n本地词面重排"),
        ("引用与置信度", "[n] 约束校验\n置信度 / 拒答"),
        ("学习工具", "出题 · 总结 · 建议\n资料片段增强"),
        ("调试与评测", "三路对照 · 消融实验\n工具结构抽检"),
        ("日志", "RAG 请求日志\n最近 300 条"),
    ]
    sw, sh = 262, 137
    sx0, sy0 = px1 + 24, top + 22
    for idx, (title, detail) in enumerate(services):
        col = idx % 4
        row = idx // 4
        x1 = sx0 + col * (sw + 19)
        y1 = sy0 + row * (sh + 16)
        draw.rounded_rectangle((x1, y1, x1 + sw, y1 + sh), radius=17, fill="#FAFDFF", outline="#CDE7F6", width=2)
        draw.text((x1 + 16, y1 + 13), title, font=font(24, True), fill=BLUE)
        draw_text(draw, (x1 + 16, y1 + 52), detail, font=font(20), fill=MUTED, max_width=sw - 32, line_gap=6)

    # --- 数据与外部服务 ---
    mysql_xy = (1240, 775, 1600, 1085)
    box(draw, mysql_xy, fill=WHITE, outline=LINE)
    draw.rounded_rectangle((1240, 775, 1600, 848), radius=22, fill=VIOLET_SOFT)
    draw.rectangle((1240, 820, 1600, 848), fill=VIOLET_SOFT)
    draw.rounded_rectangle(mysql_xy, radius=22, outline=LINE, width=3)
    draw.text((1262, 792), "MySQL 8 · studymate", font=font(26, True), fill=VIOLET_DARK)
    draw_text(draw, (1262, 868), "18 张表\n用户 / 会话 / 资料 / 社区\n学习记录 / 反馈 / 纠错\n业务数据的唯一归属",
              font=font(22), fill=TEXT, max_width=310, line_gap=8)

    index_xy = (1640, 775, 2010, 1085)
    box(draw, index_xy, fill=WHITE, outline=LINE)
    draw.rounded_rectangle((1640, 775, 2010, 848), radius=22, fill=GREEN_SOFT)
    draw.rectangle((1640, 820, 2010, 848), fill=GREEN_SOFT)
    draw.rounded_rectangle(index_xy, radius=22, outline=LINE, width=3)
    draw.text((1662, 792), "本地索引 · data/store", font=font(26, True), fill=GREEN)
    draw_text(draw, (1662, 868), "一个 docId 一个 JSON\n切片 / 页码 / 标题路径 / 全文\n摘要与知识点 / 版本",
              font=font(21), fill=TEXT, max_width=320, line_gap=8)
    draw.text((1662, 1002), "BM25 + 哈希 TF-IDF", font=font(22, True), fill=GREEN)

    llm_xy = (2050, 775, 2420, 1085)
    box(draw, llm_xy, fill=WHITE, outline=LINE)
    draw.rounded_rectangle((2050, 775, 2420, 848), radius=22, fill=AMBER_SOFT)
    draw.rectangle((2050, 820, 2420, 848), fill=AMBER_SOFT)
    draw.rounded_rectangle(llm_xy, radius=22, outline=LINE, width=3)
    draw.text((2072, 792), "大模型 API", font=font(26, True), fill=AMBER)
    draw_text(draw, (2072, 868), "DeepSeek 默认服务\n或用户自定义\nOpenAI 兼容模型",
              font=font(22), fill=TEXT, max_width=250, line_gap=8)
    draw.text((2072, 1002), "HTTPS · 可配置", font=font(22, True), fill=AMBER)

    # --- 连线 ---
    ymid = 620
    arrow(draw, (430, ymid), (520, ymid), color=VIOLET, double=True)
    label_pill(draw, (475, ymid - 46), "HTTP / JWT", size=19)
    arrow(draw, (1170, ymid), (1240, ymid), color=BLUE, double=True)
    label_pill(draw, (1205, ymid - 46), "Feign", fill="#FFFFFF", color=BLUE, size=18)
    arrow(draw, (1170, 907), (1240, 907), color=VIOLET, double=True)
    label_pill(draw, (1205, 865), "JDBC", color=VIOLET_DARK, size=18)
    arrow(draw, (1810, 710), (1810, 775), color=GREEN, double=True)
    label_pill(draw, (1810, 742), "读写", color=GREEN, size=18)
    arrow(draw, (2235, 710), (2235, 775), color=AMBER, double=True)
    label_pill(draw, (2235, 742), "HTTPS", color=AMBER, size=18)

    # 图例与说明
    draw.rounded_rectangle((70, 1140, 2420, 1300), radius=22, fill="#FFFFFF", outline="#E1E4F3", width=2)
    draw.text((96, 1164), "架构约束", font=font(27, True), fill=VIOLET_DARK)
    draw_text(draw, (232, 1163),
              "① 浏览器只调用 Java 的 /api 接口；② Java 不直接调用大模型，模型与检索能力只在 Python；③ Python 不直接访问 MySQL；"
              "④ 业务数据与向量索引职责分离，便于独立部署、测试与替换。",
              font=font(24), fill=TEXT, max_width=2135, line_gap=8)
    draw_text(draw, (96, 1249), "注：图中端口为本机默认端口；生产部署可通过反向代理/容器网络隐藏内部服务。",
              font=font(21), fill=MUTED)

    img.save(OUT / "architecture.png")
    print("saved", OUT / "architecture.png")


# ---------------------------------------------------------------------------
# 图 2：RAG 问答流程
# ---------------------------------------------------------------------------
def draw_rag_flow():
    W, H = 2500, 1270
    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    draw.text((70, 44), "RAG 问答链路：从问题到可溯源答案", font=font(56, True), fill="#1E1B4B")
    draw.text((74, 116), "查询理解 → 三路召回 → RRF 融合 → Top-K 证据 → 大模型生成 → 引用约束与置信度",
              font=font(27), fill=MUTED)

    top_boxes = [
        ("① 提问 + 多轮历史", "当前问题；最近对话用于指代消解\n附带课程 / 章节 / 知识点上下文", VIOLET, VIOLET_SOFT),
        ("② 查询理解", "口语 → 学科术语改写；意图识别\n关键词 / 知识点；课程章节识别", VIOLET, VIOLET_SOFT),
        ("③ 三路召回", "BM25 稀疏 ∥ 哈希 TF-IDF 向量余弦\n∥ 知识点 / 标题精确匹配", BLUE, BLUE_SOFT),
        ("④ RRF 融合 + 重排", "加权 RRF；文档过滤 / 片段去重\n可选本地词面重排", BLUE, BLUE_SOFT),
    ]
    bottom_boxes = [
        ("⑤ Top-K 证据片段", "保留文档名 / 页码 / 标题路径 / 版本\n拼接资料块并传入对话上下文", GREEN, GREEN_SOFT),
        ("⑥ 大模型生成", "结论 → 讲解 → 例子\n每个关键事实句末标注 [n]", GREEN, GREEN_SOFT),
        ("⑦ 引用约束校验", "有效 [n] 必须落在来源范围\n无有效引用 → 严格重试一次 → 拒答", AMBER, AMBER_SOFT),
        ("⑧ 结果与学情闭环", "置信度 / 拒答 / 来源卡片 / 逐句溯源\n反馈 → badcase → 评测集 → 再实验", AMBER, AMBER_SOFT),
    ]
    w = 540
    gap = 65
    xs = [70 + i * (w + gap) for i in range(4)]

    def draw_step(x, y, h, item):
        title, detail, accent, light = item
        box(draw, (x, y, x + w, y + h), fill=WHITE, outline="#DDE1F2")
        draw.rounded_rectangle((x, y, x + w, y + 78), radius=22, fill=light)
        draw.rectangle((x, y + 52, x + w, y + 78), fill=light)
        draw.rounded_rectangle((x, y, x + w, y + h), radius=22, outline="#DDE1F2", width=3)
        draw.text((x + 22, y + 16), title, font=font(27, True), fill=accent)
        draw_text(draw, (x + 22, y + 88), detail, font=font(21), fill=MUTED, max_width=w - 44, line_gap=7)

    # 第一行
    for i, item in enumerate(top_boxes):
        draw_step(xs[i], 205, 168, item)
        if i < 3:
            arrow(draw, (xs[i] + w, 289), (xs[i + 1], 289), color=VIOLET if i < 2 else BLUE)

    # 行间连接：从第一行末尾下行、向左绕回第二行开头
    from_x = xs[3] + w / 2
    path_y = 610
    second_y = 760
    draw.line((from_x, 373, from_x, path_y), fill=VIOLET, width=5)
    draw.line((from_x, path_y, xs[0] + w / 2, path_y), fill=VIOLET, width=5)
    arrow(draw, (xs[0] + w / 2, path_y), (xs[0] + w / 2, second_y), color=VIOLET)
    label_pill(draw, ((from_x + xs[0] + w / 2) / 2, path_y), "取 Top-K 证据片段进入生成阶段", size=21)

    # 第二行
    for i, item in enumerate(bottom_boxes):
        draw_step(xs[i], second_y, 192, item)
        if i < 3:
            arrow(draw, (xs[i] + w, second_y + 96), (xs[i + 1], second_y + 96), color=BLUE)

    # 底部说明
    notes = [
        ("拒答", "无命中或模型确认资料不足 → 拒答，置信度 ≤ 0.25", "#DC2626", "#FEF2F2"),
        ("引用", "禁止编造来源编号；无效引用会被剥离或回退", AMBER, AMBER_SOFT),
        ("可解释", "三路分数、RRF、重排、来源原文与逐句引用全部可查", GREEN, GREEN_SOFT),
    ]
    nx = 70
    for label, text, color, fill in notes:
        draw.rounded_rectangle((nx, 1015, nx + 760, 1180), radius=20, fill=fill, outline="#E7E9F7", width=2)
        draw.text((nx + 22, 1036), label, font=font(25, True), fill=color)
        draw_text(draw, (nx + 22, 1082), text, font=font(22), fill=TEXT, max_width=712, line_gap=7)
        nx += 805

    draw.text((74, 1214), "说明：真实实现中，查询理解为大模型优先、规则兜底；向量为本地哈希 TF-IDF 近似；重排为可选的本地词面重排。",
              font=font(20), fill=MUTED)
    img.save(OUT / "rag-flow.png")
    print("saved", OUT / "rag-flow.png")


if __name__ == "__main__":
    draw_architecture()
    draw_rag_flow()
