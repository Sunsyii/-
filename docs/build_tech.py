# -*- coding: utf-8 -*-
"""生成《智学伴 StudyMate · 技术文档》Word 文档。"""
from __future__ import annotations

import sys
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from docx_common import (  # noqa: E402
    add_cover, add_toc, bullets, callout, code, figure, h, load_page_map,
    new_document, numbered, para, rich_para, small_note, table,
)

NAME = "tech"
TITLE = "技术文档"


JAVA_APIS = [
    ("用户", "POST", "/api/user/register", "注册普通用户"),
    ("用户", "POST", "/api/user/login", "登录并签发 JWT"),
    ("用户", "GET", "/api/user/profile", "获取个人资料"),
    ("用户", "PUT", "/api/user/profile", "更新个人资料"),
    ("用户", "POST", "/api/user/avatar", "上传头像"),
    ("用户", "PUT", "/api/user/password", "修改密码"),
    ("模型", "GET", "/api/settings/model", "读取个人模型设置"),
    ("模型", "PUT", "/api/settings/model", "保存个人模型设置"),
    ("模型", "DELETE", "/api/settings/model", "恢复系统默认模型配置"),
    ("模型", "POST", "/api/settings/model/test", "测试模型服务连通性"),
    ("问答", "POST", "/api/chat/send", "统一智能问答；可选 docIds 非空时自动资料增强/RAG"),
    ("问答", "GET", "/api/chat/models", "可选模型清单"),
    ("问答", "GET", "/api/chat/sessions", "会话分页列表"),
    ("问答", "GET", "/api/chat/sessions/{sessionId}/messages", "会话消息明细（含来源、置信度、反馈）"),
    ("问答", "DELETE", "/api/chat/sessions/{sessionId}", "删除会话"),
    ("问答", "PUT", "/api/chat/sessions/{sessionId}", "重命名会话"),
    ("资料", "POST", "/api/docs/upload", "上传资料（course/chapter/version/scope；shared 仅管理员）"),
    ("资料", "GET", "/api/docs", "资料分页（scope=personal/shared/all，含元数据、收藏、shared/editable）"),
    ("资料", "GET", "/api/docs/{docId}", "资料详情"),
    ("资料", "DELETE", "/api/docs/{docId}", "删除资料（数据库、文件、收藏、向量索引）"),
    ("资料", "POST", "/api/docs/qa", "资料增强兼容入口（旧客户端/接口文档）"),
    ("资料", "PUT", "/api/docs/{docId}/metadata", "更新元数据并同步 Python 索引"),
    ("资料", "POST", "/api/docs/{docId}/retry", "重试解析"),
    ("资料", "POST", "/api/docs/{docId}/reindex", "重建索引"),
    ("资料", "POST", "/api/docs/{docId}/chunks/preview", "分块策略预览对比"),
    ("学习工具", "POST", "/api/generate/exercise", "生成练习题（可选 docIds）"),
    ("学习工具", "POST", "/api/generate/summary", "生成知识点总结（可选 docIds）"),
    ("学习工具", "POST", "/api/generate/advice", "生成学习建议与计划"),
    ("学习工具", "GET", "/api/generate/records", "生成记录分页"),
    ("学习工具", "GET", "/api/generate/records/{recordId}", "生成记录详情"),
    ("学习工具", "POST", "/api/generate/exercise/feedback", "练习题掌握反馈"),
    ("学情", "GET", "/api/analytics/overview", "学习总览"),
    ("学情", "GET", "/api/analytics/trend", "提问趋势（7/30/90 天）"),
    ("学情", "GET", "/api/analytics/knowledge-points", "高频知识点"),
    ("学情", "GET", "/api/analytics/weak-points", "薄弱知识点"),
    ("学情", "GET", "/api/records", "个人学习记录流水"),
    ("反馈与收藏", "POST", "/api/feedback", "提交有用/无用、原因与纠错"),
    ("反馈与收藏", "GET", "/api/favorites", "收藏资料列表"),
    ("反馈与收藏", "POST", "/api/favorites/{docId}", "收藏资料"),
    ("反馈与收藏", "DELETE", "/api/favorites/{docId}", "取消收藏"),
    ("调试", "POST", "/api/rag/debug", "代理检索调试"),
    ("调试", "GET", "/api/rag/samples", "调试样本查询列表"),
    ("调试", "POST", "/api/rag/samples", "保存调试样本"),
    ("调试", "DELETE", "/api/rag/samples/{id}", "删除调试样本"),
    ("评测", "GET", "/api/eval/samples", "评测样例列表"),
    ("评测", "POST", "/api/eval/samples", "新增评测样例"),
    ("评测", "DELETE", "/api/eval/samples/{id}", "删除评测样例"),
    ("评测", "POST", "/api/eval/run", "运行检索/问答评测与消融实验"),
    ("评测", "POST", "/api/eval/tools/evaluate", "学习工具结构合规抽检"),
    ("管理", "GET", "/api/admin/users", "用户与角色列表"),
    ("管理", "PUT", "/api/admin/users/{userId}/role", "修改用户角色"),
    ("管理", "PUT", "/api/admin/users/{userId}", "修改用户资料（昵称/邮箱/专业/年级）与封禁/解禁账号"),
    ("管理", "GET", "/api/admin/feedback/badcases", "badcase 池"),
    ("管理", "GET", "/api/admin/feedback/stats", "反馈统计"),
    ("管理", "PUT", "/api/admin/feedback/{id}", "更新反馈状态与管理员备注"),
    ("管理", "GET", "/api/admin/system", "模型服务、运营计数与 RAG 日志"),
    ("管理", "GET", "/api/admin/reports", "社区内容举报列表（管理员，可选 status）"),
    ("管理", "PUT", "/api/admin/reports/{id}", "审核社区举报：删除被举报内容或忽略（管理员）"),
    ("社区", "GET", "/api/community/posts", "社区帖子分页（type=question/resource/all）"),
    ("社区", "POST", "/api/community/posts", "发布提问帖或分享个人资料"),
    ("社区", "GET", "/api/community/posts/{postId}", "帖子详情与评论（含 AI 回答）"),
    ("社区", "DELETE", "/api/community/posts/{postId}", "删除帖子（作者或管理员）"),
    ("社区", "POST", "/api/community/posts/{postId}/like", "切换帖子点赞"),
    ("社区", "POST", "/api/community/posts/{postId}/comments", "发表评论 / 回答"),
    ("社区", "DELETE", "/api/community/comments/{commentId}", "删除评论（仅评论发布者或帖主；管理员不能直接删，须经举报审核）"),
    ("社区", "POST", "/api/community/comments/{commentId}/like", "切换用户回答点赞"),
    ("社区", "POST", "/api/community/posts/{postId}/ai-answer", "提问者本人请 AI 回答（仅一次）"),
    ("社区", "POST", "/api/community/posts/{postId}/share", "分享计数 +1"),
    ("社区", "PUT", "/api/community/posts/{postId}/visibility", "管理员或发布者设置帖子可见性：PUBLIC 所有人可见 / PRIVATE 仅发布者本人可见"),
    ("社区", "GET", "/api/community/posts/{postId}/download", "下载资料分享帖的原文件（二进制）"),
    ("社区", "POST", "/api/community/reports", "举报其他用户的帖子或评论，提交管理员审核"),
    ("资料纠错", "POST", "/api/doc-feedback", "提交默认共享资料库纠错反馈（所有登录用户）"),
    ("资料纠错", "GET", "/api/admin/doc-feedback", "管理员查看资料纠错反馈"),
    ("资料纠错", "PUT", "/api/admin/doc-feedback/{id}", "管理员更新处理状态与备注"),
]

PY_APIS = [
    ("基础", "GET", "/health", "健康检查：模型、向量库与 Key 配置"),
    ("基础", "GET", "/ai/models", "可选模型清单"),
    ("基础", "POST", "/ai/test-model", "模型连通性测试"),
    ("问答", "POST", "/ai/chat", "普通多轮问答（统一入口未选资料时使用）"),
    ("问答", "POST", "/ai/qa-docs", "RAG 资料增强问答（查询理解、检索、引用校验、置信度）"),
    ("文档", "POST", "/doc/parse", "解析资料、切块、写索引、生成摘要与知识点"),
    ("文档", "POST", "/doc/delete", "删除资料索引（幂等）"),
    ("生成", "POST", "/generate/exercise", "生成练习题（可选 docIds）"),
    ("生成", "POST", "/generate/summary", "生成知识点总结（可选 docIds）"),
    ("生成", "POST", "/generate/advice", "生成学习建议与计划"),
    ("分析", "POST", "/analytics/extract-kp", "批量抽取知识点"),
    ("RAG", "POST", "/rag/debug", "三路召回、RRF、可选重排与参数实验"),
    ("RAG", "POST", "/rag/chunks/preview", "分块策略预览与统计比较"),
    ("RAG", "POST", "/rag/reindex", "重建索引（可指定策略与参数）"),
    ("RAG", "POST", "/rag/meta", "同步课程/章节/版本元数据"),
    ("RAG", "GET", "/rag/logs", "读取最近最多 300 条 RAG 请求日志"),
    ("评测", "POST", "/rag/evaluate", "检索/问答评测与消融实验"),
    ("评测", "POST", "/rag/tools/evaluate", "学习工具结构合规抽检"),
]


def build(page_map=None):
    if page_map is None:
        page_map = load_page_map(NAME)
    doc = new_document("智学伴 StudyMate", TITLE)
    add_cover(
        doc,
        TITLE,
        "基于检索增强生成（RAG）的学习辅助系统",
        version="V2.0",
        date_text="2026 年 12 月",
        audience="开发者、答辩评审、课题指导教师与后续维护者",
    )

    chapters = [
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
    ]
    add_toc(doc, [(c, c) for c in chapters], page_map)
    h(doc, "文档信息与修订记录", 2)
    table(
        doc,
        ["版本", "日期", "说明"],
        [
            ["V1.0", "2026-11", "企业实践版技术实现：Java + Vue3 + FastAPI、P1~P11 接口与基础学习闭环。"],
            ["V2.0", "2026-12", "毕业设计增强：查询理解、混合检索/RRF/重排、引用约束、检索调试台、评测与消融、反馈运营、角色与日志；并补充默认共享资料库、学习社区、个人主页、资料纠错、提问/回答复制与用户/管理界面分离。"],
        ],
        widths=[1.0, 1.1, 5.4],
        font_size=9,
        center_cols=[0, 1],
    )

    # ------------------------------------------------------------------ 1
    h(doc, chapters[0], 1, new_page=True)
    h(doc, "1.1  项目背景与定位", 2)
    para(doc, "智学伴 StudyMate 最初是面向高校学生的智能学习助手，具备普通智能问答、课程资料问答、练习出题、知识点总结、学习建议、掌握反馈与学习分析等能力。毕业设计阶段，项目以《毕设-暂定.txt》中“智学伴（StudyMate）——基于检索增强生成（RAG）的学习辅助系统”提纲为依据，在不破坏原有学习闭环的前提下，把系统补齐为一条可解释、可评测、可持续改进的 RAG 学习辅助链路。")
    para(doc, "本项目的核心不是“接一个大模型 API”，而是围绕课程资料回答的三个问题做工程设计：① 回答是否有课程资料依据；② 依据是否可以定位到原文；③ 这种“依据”是否可以被量化比较。技术文档围绕这三个问题说明架构、数据、算法、接口、部署和测试。")
    para(doc, "2026-12 的界面整合进一步把通用问答与资料问答合并为同一个「智能问答」入口：前端不再有模式切换；统一调用 POST /api/chat/send，可选 docIds 为空时使用普通通用问答，非空时由 Java 自动路由到 RAG 资料增强链路并返回来源、置信度与引用。旧的 /api/docs/qa 路径保留以兼容既有客户端与接口文档。")
    h(doc, "1.2  与毕业设计提纲的对应", 2)
    table(
        doc,
        ["提纲模块", "主要实现载体", "本文阅读位置"],
        [
            ["1 智能问答与学习支持", "Python rag.py / vectorstore.py / prompts.py；Java DocServiceImpl、ChatServiceImpl；Vue ChatView、SourceList、SentenceTrace、GenerateView、AnalyticsView", "第 4、5、7、8 章"],
            ["2 学习资料知识库管理", "Python parsing.py、textutils.py、vectorstore.py；Java DocServiceImpl、DocController；Vue DocsView、ChunkPreviewPanel", "第 3.4、5.4、6、7.2 节"],
            ["3 检索调试台", "Python rag.debug / vectorstore.search_many；Java RagService、RagController；Vue RagDebugView", "第 4.6、5.4、7.7 节"],
            ["4 评测与实验", "Python evaluation.py；Java EvalService、EvalController；Vue EvalView", "第 7.8、10 章"],
            ["5 反馈运营与系统管理", "Java FeedbackService、AdminService；MySQL answer_feedback；Vue AdminView；Python /rag/logs", "第 5.4、6、8.4、10 章"],
            ["6 学习社区 / 个人主页 / 资料纠错（2026-12 扩展）", "Java CommunityService、DocFeedbackService、CommunityController、AdminController；Vue CommunityView、MeView、AdminDocFeedbackView、DocFeedbackModal；MySQL 5 张新表", "第 4.2、5.4、6.2、8.6、8.7 节"],
        ],
        widths=[1.35, 3.65, 1.4],
        font_size=8.6,
    )
    h(doc, "1.3  当前实现规模（核验于 2026-12-25）", 2)
    bullets(doc, [
        "浏览器可见的 Java 接口共 74 个，由 13 个 Controller 提供；Python AI 服务内部接口共 18 个。",
        "MySQL 数据库 studymate 共 19 张表：user、chat_session、chat_message、knowledge_point、doc、generate_record、exercise_feedback、study_record、model_setting、answer_feedback、favorite、rag_sample、eval_sample、community_post、community_comment、community_post_like、community_comment_like、doc_feedback、content_report。",
        "Vue 前端共 13 个路由页面（含 /login）；其中管理后台含 /admin、/admin/shared-library、/rag、/eval；原 /admin/doc-feedback 改为重定向到 /admin?tab=docFeedback。",
        "资料索引以 docId 为键保存为本地 JSON 文件，检索采用 BM25 + 哈希 TF-IDF 向量余弦 + 知识点/标题精确匹配三路召回，经加权 RRF 融合，可选本地重排。",
        "2026-12-25 增量：默认共享资料库；问题与回答气泡下方提供复制按钮；新增学习社区（提问、评论、AI 回答、点赞、分享、资料下载）、个人主页、默认数据库纠错、管理后台与用户端界面分离；共享资料库的增删改查统一收口到管理后台，用户端共享库对管理员和普通用户均只读；顶部标题栏统一隐藏说明性副标题。后续成品化调整：原独立的资料纠错页合并为「反馈运营」中的页签；「资料增强（可选）」更名为「可用资料」并支持收起/展开（localStorage 记忆）；各页面 hero 区只保留大标题、按钮及必要统计/表单，移除 eyebrow、说明段落和规则提示。",
        "2026-12-25 社区治理增量：新增 content_report 表与 user.banned 字段（19 张表、73 个 Java 接口）。用户可举报他人的帖子/评论；管理员在反馈运营的举报审核页签处理（删除内容/忽略）。评论删除仅限评论作者或帖主，管理员须经举报审核删除。管理员可编辑用户信息、封禁/解禁普通用户；封禁用户登录失败，已有 token 在拦截器中返回 401。",
        "2026-12-25 跟进：community_post 新增 visibility（PUBLIC/PRIVATE），管理员与发布者可设置仅发布者本人可见；普通用户和作者看到 PRIVATE 时文案为“仅自己可见”，管理员看他人私密帖时为“仅发布者本人可见”。列表/详情/点赞/评论/分享/下载均做可见性校验，管理员仍可查看私密帖。举报记录新增 target_post_id 与完整 target_excerpt，审核页可查看完整被举报内容并通过「查看被举报评论/帖子」直接打开原帖并高亮定位评论；Java 接口增至 74 个。",
    ])
    h(doc, "1.4  术语与符号", 2)
    table(
        doc,
        ["术语", "含义"],
        [
            ["RAG", "Retrieval-Augmented Generation，检索增强生成；先检索证据再生成答案。"],
            ["chunk（切片）", "解析后的文本片段，附页码、标题路径、序号等元数据，是索引的基本单元。"],
            ["BM25", "词项匹配的稀疏检索打分，适合术语、编号、英文缩写等精确信号。"],
            ["哈希 TF-IDF 向量", "本项目在没有 embedding 服务时使用的稠密向量近似：词项哈希到 2048 维，按 TF-IDF 加权后做余弦相似度。"],
            ["RRF", "Reciprocal Rank Fusion，按各通道排名而非原始分数融合多路结果。"],
            ["精确通道", "知识点、文档标题、章节标题与查询词项的匹配通道。"],
            ["重排", "对初排候选按查询词覆盖、精确匹配和短语命中重新打分；本项目为本地词面重排，不是 Cross-Encoder。"],
            ["引用覆盖率", "回答的句子中，带有效 [n] 引用编号的句子所占比例。"],
            ["badcase", "回答质量差、引用不实或拒答错误的反馈样例，进入管理员处理池并可回流评测集。"],
        ],
        widths=[1.15, 5.15],
        font_size=8.9,
    )

    # ------------------------------------------------------------------ 2
    h(doc, chapters[1], 1, new_page=True)
    h(doc, "2.1  设计原则", 2)
    bullets(doc, [
        ("职责分离：", "浏览器只访问 Java 的 /api；Java 不调用模型、不拼 Prompt；模型调用、文档解析、向量检索只在 Python。业务数据（MySQL）归 Java，向量索引（data/store）归 Python，双方不越界写对方存储。"),
        ("数据隔离：", "会话、个人资料、记录、反馈、评测集、模型设置等用户数据均带 userId，在 Service 层校验归属；默认共享资料（is_shared=1）对所有登录用户可读，由管理员管理。"),
        ("可解释：", "检索调试台暴露每路原始分数与排名、RRF 与重排分；资料增强问答返回来源原文、页码、标题路径、版本和句子级引用。"),
        ("可评测：", "评测集、离线指标与学习工具抽检形成可重复的验证路径；自动指标标注为代理指标，不冒充人工语义判断。"),
        ("可降级：", "查询理解失败时走规则兜底；摘要/知识点抽取失败时用截断与关键词兜底；引用生成失败时重试或拒答，而不是返回无来源的“可信”回答。"),
        ("低依赖：", "检索与重排全部本地可运行，不依赖外部向量数据库；模型服务通过 OpenAI 兼容协议可替换。"),
        ("界面分离：", "普通用户只显示学习端功能；管理员额外显示管理后台分组。路由 meta.admin、AppShell 分组、后端管理员校验三层一致；普通用户直访管理地址被重定向，调用管理接口返回无权限。"),
    ])
    h(doc, "2.2  系统总体架构", 2)
    figure(doc, "architecture.png", "图 2-1  智学伴 StudyMate 总体架构（浏览器 → Java → Python / MySQL / 本地索引 / 大模型）", 16.0)
    para(doc, "架构可概括为“两端三服务”：浏览器端 Vue 3 SPA；Java 业务后端（Spring Boot :8080）；Python AI 服务（FastAPI :8000）。另外有两个逻辑数据端：MySQL 业务库与 Python 本地索引目录；外部模型服务通过 OpenAI 兼容 API 访问。")
    h(doc, "2.3  请求链路", 2)
    table(
        doc,
        ["场景", "链路"],
        [
            ["统一问答（未选资料）", "浏览器 /api/chat/send（docIds 为空/省略）→ ChatController → ChatServiceImpl 写用户消息 → AiClient /ai/chat → Python 调用大模型 → 写 assistant 消息、知识点、学习流水 → 返回。"],
            ["资料增强问答（选中资料）", "浏览器 /api/chat/send（docIds 非空）→ ChatController 组装 DocQaDTO → DocServiceImpl 校验资料可读/归属与 READY → AiClient /ai/qa-docs（带最近对话）→ Python 查询理解 → 三路检索 + RRF + 可重排 → 大模型生成 → 引用校验/拒答/置信度 → Java 保存消息、sources、confidence、refused、queryAnalysis → 返回。"],
            ["兼容资料问答入口", "浏览器 /api/docs/qa → DocServiceImpl → 与上面资料增强路径相同；保留给旧客户端/接口文档，统一前端已改用 /api/chat/send。"],
            ["资料上传", "浏览器 multipart /api/docs/upload（course/chapter/version/scope）→ DocServiceImpl 保存 MySQL 记录（is_shared 由 scope 决定）与原始文件 → parseExecutor 异步 → AiClient /doc/parse → Python 解析/切块/写 JSON 索引/摘要/KP → Java 更新 doc 状态为 READY/FAILED → 前端每 2 秒轮询。"],
            ["检索调试", "浏览器 /api/rag/debug → RagService 注入用户模型设置 → AiClient /rag/debug → Python 查询理解（可关）+ 检索 → 返回每路分数、排名、片段、耗时。"],
            ["评测", "浏览器 /api/eval/run → EvalService → AiClient /rag/evaluate → Python 遍历样例（检索，或完整 RAG 问答）→ 返回 metrics 与明细 → 前端渲染图表/CSV。"],
            ["反馈运营", "浏览器 /api/feedback 或 /api/admin/** → Java 写入/读取 answer_feedback → Vue AdminView 显示 badcase 池、统计与处理状态。"],
            ["学习社区（提问/评论）", "浏览器 /api/community/posts/** → CommunityController → CommunityService 校验作者/类型/长度 → MyBatis 写 community_post、community_comment、点赞表并更新计数 → Vue CommunityView 展示列表与详情。"],
            ["社区 AI 回答", "仅提问者本人调用 /api/community/posts/{id}/ai-answer → CommunityService 调 AiClient /ai/chat（使用提问者模型设置）→ 写入 comment_type=ai 的评论、comment_count+1；不写聊天会话。"],
            ["社区资料分享/下载", "分享：POST /api/community/posts（resource + docId）→ 校验本人非共享 READY 资料后写帖；下载：GET /api/community/posts/{id}/download → 校验原资料 READY 与文件存在 → download_count+1 → 返回原文件二进制流。"],
            ["资料纠错", "浏览器 POST /api/doc-feedback → DocFeedbackService 校验共享资料/类别/说明 → 写 doc_feedback；管理员 /api/admin/doc-feedback → 列表与处理状态/备注。"],
            ["个人主页", "浏览器 /me → MeView 并行调用已有 overview、profile、docApi.list(personal/shared)、records、generate records API；前端按页签聚合，不新增后端接口。"],
        ],
        widths=[1.25, 5.1],
        font_size=8.4,
    )
    h(doc, "2.4  技术栈", 2)
    table(
        doc,
        ["层", "技术 / 版本", "用途"],
        [
            ["前端", "Vue 3.5.13、Vite 6.0.7、Vue Router 4.5.0", "单页应用、路由与构建；<script setup> 组合式 API。"],
            ["前端", "Axios 1.7.9、ECharts 5.6.0、marked 15.0.4、DOMPurify 3.2.3", "统一请求、趋势/评测图表、Markdown 渲染与净化。"],
            ["Java", "Spring Boot 3.5.15、OpenFeign（Spring Cloud 2025.0.0）、MyBatis starter 3.0.5、PageHelper 2.1.0", "REST 接口、服务编排、Feign 内部调用、ORM 与分页。"],
            ["Java", "MySQL Connector、jjwt 0.12.5、jBCrypt 0.4、Lombok", "数据库连接、JWT、口令哈希、简化 POJO。"],
            ["Python", "FastAPI、Uvicorn、Pydantic 2、python-multipart、python-dotenv", "AI 服务、参数校验、multipart 上传、配置加载。"],
            ["Python", "OpenAI SDK（OpenAI 兼容协议）、pypdf、python-docx、NumPy、jieba（可选）", "模型调用、PDF/Word 解析、向量计算、中文分词。"],
            ["数据", "MySQL 8.0；本地 JSON 索引", "业务数据；每资料一份检索切片 JSON。"],
            ["外部", "DeepSeek 默认；任意 OpenAI 兼容模型服务", "回答、改写、出题、总结、建议、摘要与知识点抽取。"],
        ],
        widths=[0.7, 2.75, 2.9],
        font_size=8.4,
    )
    para(doc, "注：项目同时保留对旧版接口的兼容。智能问答、资料解析、生成等核心流程仍然可以用原有请求体调用；新增字段均有默认值。")

    # ------------------------------------------------------------------ 3
    h(doc, chapters[2], 1, new_page=True)
    h(doc, "3.1  运行环境", 2)
    table(
        doc,
        ["组件", "要求 / 本机验证", "说明"],
        [
            ["操作系统", "Windows 10/11（本机 Windows）", "一键启动器为 PowerShell 脚本；核心服务本身跨平台。"],
            ["JDK", "21 及以上（本机使用 JDK 22 运行）", "pom.xml 的 java.version 为 21；可直接用系统 java 或 mvnw。"],
            ["Node.js", "18 及以上（本机 Node 24）", "构建与运行 Vite 前端。"],
            ["Python", "3.10 及以上（本机 3.14）", "需安装 requirements.txt 中依赖；.venv 失效时启动器自动尝试系统 Python。"],
            ["MySQL", "8.x，3306 端口", "数据库 studymate；启动器会尝试启动 MySQL80 服务。"],
            ["LibreOffice", "可选", "仅老版 .doc 解析需要；未安装时 .doc 会失败，建议上传 .pdf / .docx。"],
            ["浏览器", "Edge / Chrome 等 Chromium 内核", "用于 Vue 页面与 ECharts。"],
        ],
        widths=[0.9, 2.1, 3.3],
        font_size=8.8,
    )
    h(doc, "3.2  目录结构", 2)
    code(doc, "D:\\桌面\\企业实践\\\n├─ launcher\\                 一键启动、停止、使用说明\n├─ StudyMate\\                Spring Boot 业务后端\n│  ├─ src\\main\\java\\com\\just\\studymate\\...\n│  ├─ src\\main\\resources\\mapper\\*.xml\n│  ├─ schema\\studymate.sql                 全量建库脚本\n│  ├─ schema\\upgrade-2026-12-rag.sql       旧库升级脚本\n│  ├─ schema\\upgrade-2026-12-shared-library.sql  默认共享资料库迁移\n│  ├─ uploads\\                             上传的原始资料\n│  └─ target\\StudyMate-0.0.1-SNAPSHOT.jar\n├─ studymate-ai\\             FastAPI AI 服务\n│  ├─ app\\rag.py / vectorstore.py / evaluation.py / ...\n│  ├─ app\\routers\\...\n│  ├─ data\\store\\{docId}.json               本地检索索引\n│  ├─ tests\\selftest.py、rag_unit_test.py\n│  └─ .env / .env.example\n├─ studymate-web\\            Vue 3 前端\n│  ├─ src\\views\\...（Chat/Docs/Generate/Analytics/RagDebug/Eval/Admin/...）\n│  ├─ src\\components\\...\n│  └─ dist\\                                npm run build 产物\n├─ .runtime\\logs\\            运行日志\n├─ docs\\                     本文档及配套文档、图片、生成脚本\n├─ RAG改造说明.md            改造清单\n└─ 智能学习助手-接口文档.md  原统一接口契约（附 2026-12 增强说明）")
    h(doc, "3.3  配置项", 2)
    para(doc, "Python 服务配置位于 studymate-ai\\.env（可参考 .env.example）。.env 不应提交到版本库；实际密钥只在本地配置，本文不记录任何真实密钥。")
    table(
        doc,
        ["变量", "默认", "说明"],
        [
            ["DEEPSEEK_API_KEY", "（空）", "默认模型服务密钥；不配置则所有生成类功能不可用。"],
            ["LLM_BASE_URL", "https://api.deepseek.com", "OpenAI 兼容地址。"],
            ["LLM_MODEL", "deepseek-flash", "默认模型；必须与上游支持的模型名一致。"],
            ["LLM_MODELS", "内置列表", "前端建议模型清单（逗号分隔，可写 id=显示名）。"],
            ["LLM_TIMEOUT / MAX_RETRIES", "60 / 1", "普通与重试超时（秒）/ 失败重试次数。"],
            ["LLM_GEN_TIMEOUT", "75", "长生成（问答/出题/总结/建议）超时。"],
            ["LLM_KP_TIMEOUT", "25", "知识点与查询理解等短任务超时。"],
            ["AI_HOST / AI_PORT", "0.0.0.0 / 8000", "FastAPI 监听地址与端口。"],
            ["STORE_DIR", "./data/store", "本地索引目录（相对 studymate-ai）。"],
            ["VECTOR_DB_NAME", "local-tfidf-bm25", "健康检查回显的向量库标识。"],
            ["CHUNK_SIZE / CHUNK_OVERLAP", "700 / 120", "默认分块长度与重叠字数。"],
            ["DEFAULT_TOP_K / MAX_TOP_K", "4 / 10", "资料增强问答默认与最大返回片段数。"],
        ],
        widths=[1.8, 1.35, 3.25],
        font_size=8.5,
    )
    para(doc, "Java 配置位于 StudyMate\\src\\main\\resources\\application.yml。关键项如下：")
    table(
        doc,
        ["配置", "默认 / 说明"],
        [
            ["server.port", "8080"],
            ["spring.datasource.url", "jdbc:mysql://localhost:3306/studymate?useUnicode=...&serverTimezone=Asia/Shanghai"],
            ["spring.datasource.username / password", "MySQL 连接账号与口令；当前本机演示配置应仅用于本地，正式部署需替换为安全值。"],
            ["spring.servlet.multipart.max-file-size / max-request-size", "20MB / 20MB"],
            ["spring.cloud.openfeign.client.config.ai-service", "connect-timeout: 3000；read-timeout: 360000（毫秒）"],
            ["studymate.jwt.secret-key / ttl / token-name", "JWT 密钥 / 604800000 ms（7 天）/ token"],
            ["studymate.upload-dir", "./uploads"],
            ["python.base-url", "http://localhost:8000"],
        ],
        widths=[2.35, 4.05],
        font_size=8.5,
    )
    callout(doc, "安全提示：",
            "application.yml 中的 JWT 密钥、数据库口令以及 .env 中的模型密钥都属于敏感配置。项目交付的本地配置便于演示，正式部署前必须更换，并避免把 .env 或完整配置截图放入文档/公开仓库。",
            tone="warn")
    h(doc, "3.4  数据库初始化与迁移", 2)
    para(doc, "新环境使用全量建库脚本 StudyMate\\schema\\studymate.sql；已有旧库依次执行增量脚本 StudyMate\\schema\\upgrade-2026-12-rag.sql、StudyMate\\schema\\upgrade-2026-12-shared-library.sql、StudyMate\\schema\\upgrade-2026-12-community.sql。本机已完成三次增量迁移，无需重复执行；重复执行 ALTER TABLE 会提示列已存在。")
    code(doc, ":: 新环境（以实际数据库账号为准）\nmysql -uroot -p --default-character-set=utf8mb4 < D:\\桌面\\企业实践\\StudyMate\\schema\\studymate.sql\n\n:: 旧库升级（在 PowerShell 中）\nGet-Content 'D:\\桌面\\企业实践\\StudyMate\\schema\\upgrade-2026-12-rag.sql' -Raw -Encoding UTF8 |\n  & 'C:\\Program Files\\MySQL\\MySQL Server 8.0\\bin\\mysql.exe' -uroot -p --default-character-set=utf8mb4\n")
    bullets(doc, [
        "schema/studymate.sql 已同步全部新字段与新表，适合全新安装。",
        "upgrade-2026-12-rag.sql 会为旧库添加 role、课程/章节/版本、confidence/refused/query_analysis 等字段，创建 answer_feedback、favorite、rag_sample、eval_sample，并把演示账号设为 ADMIN、为已有演示资料回填课程与章节。",
        "upgrade-2026-12-shared-library.sql 会添加 doc.is_shared 字段与索引，并把演示管理员已有的 READY 资料纳入默认共享资料库；studymate.sql 已包含 is_shared 字段。",
        "upgrade-2026-12-community.sql 会创建 community_post、community_comment、community_post_like、community_comment_like、doc_feedback 5 张表；studymate.sql 已包含这 5 张表。upgrade-2026-12-moderation.sql 新增 user.banned 与 content_report 表。当前数据库共 19 张表。",
        "当前业务关系通过 user_id 等逻辑字段维护，没有数据库外键；服务层负责归属校验与逐条删除清理。",
    ])
    h(doc, "3.5  启动、停止与健康检查", 2)
    numbered(doc, [
        "双击 launcher\\start-studymate.bat；或执行 PowerShell：& '...\\launcher\\launch-studymate.ps1' -NoBrowser。",
        "启动器依次检查 MySQL，拉起 Python（8000）→ Java（8080）→ Vue（5173），等待健康后记录 PID 到 .runtime\\services.json。已在运行的服务会被跳过。",
        "停止：launcher\\stop-studymate.bat；它只结束命令行包含本项目路径或 .runtime 记录的进程。",
        "日志：.runtime\\logs\\ai.log、java.log、web.log 及对应的 .err.log。",
    ])
    table(
        doc,
        ["检查", "地址 / 方式"],
        [
            ["Python 探活", "GET http://127.0.0.1:8000/health → {code:1,data:{status:'UP',model,...}}"],
            ["Swagger", "http://127.0.0.1:8000/docs"],
            ["Java", "http://127.0.0.1:8080/api/user/login（POST）等需登录的接口；直接打开根路径可能 401/404"],
            ["前端", "http://127.0.0.1:5173/"],
            ["端口监听", "Get-NetTCPConnection -LocalPort 8000,8080,5173 -State Listen"],
        ],
        widths=[1.15, 5.0],
        font_size=8.8,
    )
    h(doc, "3.6  手工开发启动与构建", 2)
    code(doc, ":: Python（建议先激活环境或确认系统 Python 装齐依赖）\ncd D:\\桌面\\企业实践\\studymate-ai\npython run.py\n\n:: Java（修改代码后）\ncd D:\\桌面\\企业实践\\StudyMate\n.\\mvnw.cmd clean package -DskipTests\njava -jar target\\StudyMate-0.0.1-SNAPSHOT.jar\n\n:: 前端\ncd D:\\桌面\\企业实践\\studymate-web\nnpm install        :: 首次\nnpm run dev        :: 开发服务器 :5173\nnpm run build      :: 生产构建 dist/")
    para(doc, "注意：Windows 下正在运行的 jar 会被锁定，执行 Maven package 前必须先用停止脚本结束 Java 服务，否则 repackage 会因无法重命名 jar.original 而失败。")
    h(doc, "3.7  生产部署建议", 2)
    bullets(doc, [
        "当前一键启动器以本机开发为主：前端由 Vite dev server 提供，Java 以 jar 直接运行，Python 由 Uvicorn 启动。",
        "正式部署时可用 Nginx 托管 studymate-web/dist，并把 /api 反向代理到 Java:8080；Python:8000 只在内网可达，不向公网暴露 /docs 与 /rag/**（除非确需调试）。",
        "更换 application.yml 的默认数据库口令与 JWT 密钥；通过进程管理器或容器编排守护 Python、Java；配置 HTTPS 与访问日志。",
        "为 MySQL 与 uploads/data/store 配置定期备份；限制上传目录执行权限；只开放必要的出站模型 API 访问。",
    ])

    # ------------------------------------------------------------------ 4
    h(doc, chapters[3], 1, new_page=True)
    h(doc, "4.1  工程结构", 2)
    code(doc, "studymate-web/\n├─ src/\n│  ├─ api/index.js          全部 /api 请求与拦截器\n│  ├─ router/index.js       路由与登录守卫\n│  ├─ store/auth.js         token / user 的 lightweight reactive store\n│  ├─ components/           AppShell、SourceList、SentenceTrace、ChunkPreviewPanel、MarkdownText、ExerciseList、ModalDialog、PagerBar…\n│  ├─ views/                ChatView、DocsView、GenerateView、AnalyticsView、RagDebugView、EvalView、AdminView、SettingsView、ProfileView、LoginView\n│  ├─ utils/                echarts、format、toast\n│  └─ styles/main.css       全局设计变量与响应式样式\n├─ dist/                    npm run build 产物\n├─ vite.config.js           端口与 /api 代理（→8080）\n└─ package.json")
    h(doc, "4.2  页面与路由", 2)
    table(
        doc,
        ["路由", "页面组件", "职责 / RAG 关系"],
        [
            ["/login", "LoginView", "登录、注册；保存 token 与基础用户信息。"],
            ["/chat", "ChatView", "统一智能问答（无模式切换）；「可用资料」面板含资料搜索、课程筛选、资料胶囊、知识点联想，可收起/展开并记忆偏好；未选资料走普通问答，选中资料自动走 RAG；共享资料标记与问题/回答复制按钮。"],
            ["/docs", "DocsView", "「我的资料」与「共享资料库（默认）」两个标签；只允许在「我的资料」页签上传个人资料；共享库对所有角色只读，可查看、收藏、反馈与基于资料提问；共享资料的写操作不在用户端展示。"],
            ["/community", "CommunityView", "社区动态、提问/资料分享发布、帖子详情、评论、作者 AI 回答、帖子/评论点赞、复制分享链接、资料下载。"],
            ["/generate", "GenerateView", "出题/总结/建议/记录；出题与总结可选资料依据。"],
            ["/analytics", "AnalyticsView", "学习总览、趋势、高频/薄弱知识点、记录流水、Word/PDF 导出。"],
            ["/me", "MeView", "个人主页：个人数据库、默认数据库（只读，可反馈）、提问/习题/建议/总结记录、资料纠错弹窗。"],
            ["/rag", "RagDebugView（管理员）", "检索调试：查询、参数、三路对照、融合列表、分块预览、样本查询。"],
            ["/eval", "EvalView（管理员）", "评测集、消融、问答引用评测、ECharts 图表、CSV、学习工具抽检。"],
            ["/admin", "AdminView（管理员）", "五个页签：问答反馈（badcase）、资料纠错（内嵌 AdminDocFeedbackView）、举报审核（内嵌 AdminReportsView）、用户与权限、模型服务与系统。"],
            ["/admin/shared-library", "DocsView（adminMode=true，管理员）", "共享资料库管理：上传共享资料、修改元数据、重试解析、索引重建、分块预览与删除；普通用户路由守卫不可进入。"],
            ["/settings", "SettingsView", "个人模型/API/Key 配置与连接测试。"],
            ["/profile", "ProfileView", "账号设置：资料、头像、改密、个人收藏。"],
        ],
        widths=[0.65, 1.1, 4.55],
        font_size=8.7,
    )
    h(doc, "4.3  API 封装与拦截器", 2)
    para(doc, "src/api/index.js 基于 Axios 创建 http 实例，baseURL=/api，默认超时 150 秒；评测接口单独设置 360 秒超时。请求拦截器在存在 token 时添加请求头 token；响应拦截器按统一信封 {code,msg,data} 判定：code=1 返回 data，code=0 使用后端 msg 弹出错误并 reject。HTTP 401 时清除本地登录态并跳转 /login?redirect=...。")
    bullets(doc, [
        "前端不直接调用 Python 的 8000 端口；开发期通过 Vite 的 /api 代理访问 Java:8080。",
        "上传资料使用 FormData，不手动设置 Content-Type；由浏览器生成 multipart boundary。",
        "所有失败提示统一使用后端 msg，前端不重复硬编码错误文案；这保证了 Java 与 Python 的标准错误文案能原样展示。",
        "API 模块按业务域导出 userApi、chatApi、docApi、generateApi、analyticsApi、settingsApi、feedbackApi、favoriteApi、docFeedbackApi、communityApi、ragApi、evalApi、adminApi；社区数据通过同一 http 实例携带 token。",
    ])
    h(doc, "4.4  登录态与状态管理", 2)
    para(doc, "项目不引入 Pinia/Vuex，使用 src/store/auth.js 的 reactive 对象保存 token 与 user，并持久化到 localStorage 的 studymate.auth 键。路由守卫在进入非 public 路由时检查 token，没有则跳转登录；登录后如果访问 /login 则回到 /chat；若访问 meta.admin=true 的路由而角色不是 ADMIN，则重定向到 /chat。AppShell 在挂载时调用 /api/user/profile 补齐 role 等字段（兼容从旧版本保存的登录态），并按 auth.user.role 决定是否显示「管理后台」分组。")
    h(doc, "4.5  关键组件", 2)
    table(
        doc,
        ["组件", "职责"],
        [
            ["AppShell", "左侧导航、顶部标题与角色标签、用户卡片、退出登录；按 role 过滤管理员菜单。"],
            ["SourceList", "来源卡片：引用编号、文档名、页码、可信度、版本、标题路径；支持展开完整 content、来源高亮、按文档筛选。"],
            ["SentenceTrace", "逐句溯源：从回答中切出带 [n] 的句子，显示可点击引用；点击后通过事件联动 SourceList 高亮来源。"],
            ["ChunkPreviewPanel", "分块对比面板：调用 /api/docs/{id}/chunks/preview，展示当前/预览统计、块列表与展开原文。"],
            ["MarkdownText", "marked 解析 + DOMPurify 白名单净化；将 <table> 包入横向滚动容器，防止窄气泡中列被压扁。"],
            ["DocFeedbackModal", "默认数据库纠错反馈弹窗：问题类型、页码、问题描述；供 DocsView 与 MeView 复用。"],
            ["ExerciseList", "练习题展示、逐题「已掌握 / 未掌握」反馈。"],
            ["ModalDialog / PagerBar / EmptyState / ToastHost", "通用弹窗、分页、空状态与轻提示。"],
        ],
        widths=[1.35, 5.0],
        font_size=8.8,
    )
    h(doc, "4.6  新增页面要点", 2)
    bullets(doc, [
        ("RagDebugView：", "form 保存 query、docIds、topK、useRewrite、useRerank、rrfK 与三路权重、chunkStrategy、chunkSize、chunkOverlap；预设按钮一键切换实验配置；channelColumns 将结果按 bm25/vector/exact/finalScore 排序取前三；样本列表支持保存/载入/删除。"),
        ("EvalView：", "加载资料与评测集；维护 selectedIds；检索模式生成 4 组实验（include rewrite 时 5 组）；问答模式生成单个 useQa 实验；ECharts 用柱状图展示 Recall/MRR/nDCG；CSV 由前端 Blob 生成；工具抽检调用 /eval/tools/evaluate。"),
        ("AdminView：", "五个 tab：问答反馈（筛选、标注弹窗、回流评测集）、资料纠错（内嵌 AdminDocFeedbackView，支持状态筛选、处理/标注、统计）、举报审核（内嵌 AdminReportsView，待审核/已删除/已忽略筛选，处理弹窗可删除内容或忽略并填写备注）、用户与权限（角色下拉、编辑用户信息、封禁/解禁普通用户）、模型服务与系统（健康、模型清单、运营计数、检索请求日志、最近反馈动态）；onMounted 支持 route.query.tab=docFeedback / reports 直达，管理台 sidebar 只保留一个反馈运营入口。管理默认资料库按钮进入 adminSharedDocs 管理页，不再跳到用户端共享库标签。"),
        ("DocsView（2026-12 共享库管理收口）：", "组件通过 props.adminMode 区分用户端与管理工作台。/docs：scope=personal|shared 切换，只有「我的资料」显示上传区，handleFiles 的 targetScope 恒为 personal（管理员在用户端也不能上传共享资料）；共享库上传、编辑、重建、重试、删除均不展示。详情里 detailManageable = adminMode ? doc.editable : (!doc.shared && doc.editable)，共享库输入禁用且隐藏保存/重建/重试。管理后台 /admin/shared-library 复用 DocsView 并传 adminMode=true：scope 固定 shared、显示上传区、可按 canManageDoc(doc) 删除，详情展示保存元数据、重建/重试，且不显示用户纠错按钮。普通用户与管理员的 /docs?scope=shared 都只读，管理员额外看到前往管理后台的链接。"),
        ("ChatView（2026-12 统一问答、搜索、复制与共享）：", "去掉 mode ref 与模式切换 UI；单一输入框下方始终显示「可用资料」面板，标题右侧提供收起/展开按钮，docPanelOpen 与 localStorage 的 studymate.chat.docPanelOpen 同步，收起时仅保留标题栏（有选中时显示已选数量），选中资料仍保留；路由带 docs 参数时 setDocPanelOpen(true) 自动展开。docKeyword 对 fileName/course/chapter/共享标记/knowledgePoints 做大小写不敏感匹配，配合 courseFilter 生成 visibleReadyDocs；资料胶囊显示共享标记并支持最多 5 篇选择/清空。发送统一调用 chatApi.send，仅当 selectedDocIds 非空时携带 docIds；清空选择即回到普通问答。loadReadyDocs 使用 scope=all 合并个人与共享 READY 资料；每个非 pending 消息的 bubble 下方渲染 copy-row，按钮调用 writeClipboard（Clipboard API + textarea 兼容回退），复制内容为消息 content 原文。"),
        ("CommunityView：", "动态列表按 post_type 过滤；详情弹窗加载 post + comments；发帖使用同一 postApi 的 postType=question/resource；提问者本人且无 AI 回答时才显示「请 AI 回答」；点赞、评论、分享、下载、删除均通过 communityApi；下载通过 axios responseType=blob 并自动保存原文件名；/community?post=ID 可直接打开分享详情。"),
        ("MeView：", "并行加载 overview、profile、我的个人数据库（scope=personal）、默认数据库（scope=shared）、question/doc_qa 学习记录，以及 exercise/advice/summary 生成记录；四个记录页签按记录类型切换；默认数据库行提供「反馈」打开 DocFeedbackModal。"),
        ("AdminDocFeedbackView：", "不再单独占路由；作为「反馈运营」的资料纠错页签嵌入 AdminView。加载 /api/admin/doc-feedback 列表，按状态筛选并统计；顶部保留四张统计卡，处理弹窗调用 PUT /api/admin/doc-feedback/{id}，保存后重新加载；未单独设置大标题/说明/eyebrow，沿用父页面标题。"),
        ("AppShell（界面分离与标题精简）：", "用户端 navs 与 adminNavs 分开定义；visibleAdminNavs 仅在 auth.user.role=ADMIN 时返回管理后台分组（反馈运营、共享资料库、检索调试台、评测与实验）；普通用户只渲染用户端菜单，侧栏支持纵向滚动。顶部标题栏只渲染 route.meta.title 对应的 h2，不再渲染 subtitle 小字；登录页不展示演示凭据，顶部栏不显示版本/技术徽章。"),
        ("Headline 精简（成品化）：", "CommunityView、RagDebugView、EvalView、AdminView、MeView 的头部说明区删除 eyebrow、说明段落、规则提示文案；保留 h3 大标题和操作按钮，同时保留统计卡、搜索/输入表单、个人信息与功能按钮等必要控件。AdminDocFeedbackView 的独立 feedback-hero 删除，只保留统计与反馈列表；资料纠错管理不再单独占菜单/路由，统一进入 AdminView 的 docFeedback 页签。"),
    ])
    h(doc, "4.7  样式与可读性", 2)
    para(doc, "全局样式使用 CSS 变量（主色 #4f46e5、渐变、圆角、间距），主体为浅色背景卡片布局；窄屏通过媒体查询把多列网格折叠为单列。Git 类操作/长表格通常允许横向滚动；回答气泡最大宽度约 760px，长表格由 MarkdownText 额外包一层滚动容器。图表在容器有真实尺寸后初始化并在窗口 resize 时重绘。")

    # ------------------------------------------------------------------ 5
    h(doc, chapters[4], 1, new_page=True)
    h(doc, "5.1  后端分层与包结构", 2)
    code(doc, "com.just.studymate\n├─ controller       13 个 REST Controller（用户、问答、资料、生成、分析、设置、反馈、收藏、调试、评测、管理、社区、资料纠错）\n├─ service / impl   领域服务：User、Chat、Doc、Generate、Analytics、ModelSetting、Feedback、Favorite、Rag、Eval、Admin、Community、DocFeedback\n├─ mapper           MyBatis Mapper 接口与 resources/mapper/*.xml\n├─ client           AiClient（OpenFeign）及内部 DTO\n├─ pojo             entity / dto / vo\n├─ config           WebMvcConfiguration、解析线程池、静态资源映射\n├─ interceptor      JwtTokenUserInterceptor\n├─ handler          GlobalExceptionHandler\n├─ result           Result<T> / PageResult<T>\n├─ context          BaseContext（ThreadLocal 当前用户）\n├─ exception        BaseException、ParameterErrorException、AiServiceException…\n└─ utils            JWT、BCrypt、AES-GCM、JSON、模型名校验")
    h(doc, "5.2  请求处理流水线", 2)
    numbered(doc, [
        "请求进入 Spring MVC；/api/**（除 register/login）先经过 JwtTokenUserInterceptor，读取请求头 token，解析 JWT 的 userId 写入 BaseContext。",
        "Controller 接收 DTO / 路径参数 / multipart，调用 Service；Service 用 BaseContext.getCurrentId() 做归属校验并组织业务。",
        "业务数据通过 MyBatis Mapper 读写 MySQL；需要 AI 能力时通过 AiClient 的 OpenFeign 调用 Python:8000。",
        "返回统一 Result<T>：{code:1|0, msg, data}；分页为 {total, records}。业务异常由 GlobalExceptionHandler 转为 code=0 + 可读 msg；未登录由拦截器返回 HTTP 401。",
        "Python 返回的 {code,msg,data} 由 AiClient 反序列化为 AiResult<T>；Service 将失败 msg 透传或翻译为异常，前端只展示后端 msg。",
    ])
    h(doc, "5.3  认证、角色与归属校验", 2)
    bullets(doc, [
        "JWT：登录成功时 Java 签发 token，claims 放入 userId，有效期 604800000ms（7 天）；默认 token 请求头名为 token。",
        "BaseContext：ThreadLocal 保存当前 userId，由拦截器设置；Service 中所有用户数据查询都带 userId。",
        "归属校验：会话、消息、资料、生成记录、评测样例、收藏等均检查 user_id 与当前用户一致；不属于当前用户的资源抛“无权访问该资源”。",
        "管理员：AdminService.requireAdmin() 查询当前用户角色；非 ADMIN 一律拒绝 /api/admin/**；RagService 与 EvalService 的公开方法也调用 requireAdmin()，因此 /api/rag/**、/api/eval/** 仅管理员可用。管理员不能取消自己的管理员角色。",
        "口令：BCrypt 加密存储，登录与改密使用 BCrypt.matches；不存储明文口令。",
        "API Key：ModelSettingServiceImpl 用 CryptoUtil 以服务端密钥做 AES-GCM 加密后写入 model_setting.api_key；返回给前端只给 apiKeyMasked/apiKeySet。",
    ])
    h(doc, "5.4  服务模块职责", 2)
    table(
        doc,
        ["服务", "主要职责"],
        [
            ["UserServiceImpl", "注册、登录、资料、头像、改密；角色默认 USER；校验用户名/口令/邮箱格式与头像文件头。"],
            ["ChatServiceImpl", "会话列表/新建/重命名/删除；通用智能问答历史与落库；知识点与学习流水；模型清单。ChatController 在 /api/chat/send 收到非空 docIds 时转给 DocService，否则仍由本服务处理。"],
            ["DocServiceImpl", "资料上传（读一次字节、落盘、异步解析；scope 决定个人/共享，共享仅管理员）、状态轮询、详情、元数据、重试、索引重建、分块代理、收藏状态、删除清理、资料增强问答（RAG）与消息落库；getAccessibleDoc/getManageableDoc 区分可读与管理权限。"],
            ["GenerateServiceImpl", "出题/总结/建议生成与记录；练习反馈；校验 docIds 归属与 READY；调用 Python 生成。"],
            ["AnalyticsServiceImpl", "总览、趋势、高频/薄弱知识点、学习记录分页。"],
            ["ModelSettingServiceImpl", "用户模型配置读取/保存/重置/连通测试；请求模型优先级解析；密钥加解密。"],
            ["FeedbackService", "校验消息归属与 assistant 身份；upsert 回答反馈；提供按消息查询。"],
            ["FavoriteService", "校验资料归属；增删查收藏。"],
            ["RagService", "检索调试与样本查询；注入当前用户模型配置；错误翻译；所有公开方法先 requireAdmin。"],
            ["EvalService", "评测样例 CRUD、校验用户资料、组装评测请求（含模型配置）、学习工具抽检；所有公开方法先 requireAdmin。"],
            ["AdminService", "管理员校验、用户列表、角色修改、badcase 列表/更新/统计、系统健康/模型/日志/运营计数。"],
            ["CommunityService", "社区帖子/评论/点赞/分享/下载；资料分享仅本人 READY 个人资料；AI 回答仅提问者本人且每题一次；删除帖子级联清理回答、点赞；删除个人资料时同步下架对应资源帖。"],
            ["DocFeedbackService", "默认共享资料库纠错反馈：仅共享资料可提交；管理员 listAll/updateStatus；状态与备注校验。"],
        ],
        widths=[1.68, 4.77],
        font_size=8.35,
    )
    h(doc, "5.5  AI 服务集成（OpenFeign）", 2)
    para(doc, "AiClient 使用 @FeignClient(name=\"ai-service\", url=\"${python.base-url}\") 直连 Python:8000，不通过注册中心。application.yml 中连接超时 3000ms、读取超时 360000ms（评测会串行调用模型，因此较原 120s 放宽）。所有接口统一接收/返回 JSON 小驼峰字段；文档解析使用 multipart @RequestPart(\"file\") 并附带 docId、userId、course、chapter、version query 参数。")
    bullets(doc, [
        "Java 不直接访问 DeepSeek。所有 Prompt、模型调用、JSON 校验与解析都在 Python 中；Java 只负责业务编排与落库。",
        "Feign 超时或业务 code=0 时，Java 转为 AiServiceException 或保留 Python 的可读 msg，前端显示后端的提示。",
        "模型选择：ModelSettingService.resolve(userId, requestedModel) 返回 target.model/baseUrl/apiKey；优先级为请求显式 model > 用户设置 model > 默认模型；地址/密钥只用用户设置，空则由 Python .env 回落。",
        "所有内部接口返回统一信封；Python 镜像在 HTTP 状态码上也恒为 200（业务 code 区分），避免 Feign 将业务错误当网络错误。",
    ])
    h(doc, "5.6  外部接口通用约定", 2)
    bullets(doc, [
        "统一响应：{code:1 成功 / 0 失败, msg:\"...\", data:...}；除登录态失效 HTTP 401 外，业务错误也返回 HTTP 200。",
        "认证：除 /api/user/register、/api/user/login 外，/api/** 需请求头 token。",
        "分页：请求 page（默认 1）、pageSize（默认 10，最大 50）；返回 data={total, records}。",
        "时间：yyyy-MM-dd HH:mm:ss；ID：number；字段：全链路小驼峰。",
        "文件上传：pdf/doc/docx，单文件 ≤20MB；scope=personal|shared，shared 仅管理员；资料增强问答 1~5 篇、问题 ≤2000 字。",
        "二进制下载：GET /api/community/posts/{postId}/download 成功时直接返回文件流（Content-Disposition: attachment），不使用 Result 信封；失败仍为统一 JSON 错误。",
        "社区限制：帖子标题 2~100 字、内容 ≤2000 字；评论 1~1000 字；帖子/评论点赞接口为幂等切换；AI 回答仅提问者本人且每题一条；分享计数为递增；下载资料仅 resource 帖且原资料 READY。",
        "统一问答：POST /api/chat/send 的 ChatSendDTO 新增可选 docIds（1~5 篇）。docIds 非空时 ChatController 转换为 DocQaDTO，自动调用 DocService.qaDoc 走资料增强（RAG）并返回 sources/confidence/queryAnalysis；为空或省略时走 ChatService.send 普通问答。两种路径响应均为 ChatSendVO；/api/docs/qa 保留兼容。",
    ])
    h(doc, "5.7  Java 外部接口清单（74 个）", 2)
    table(
        doc,
        ["模块", "方法", "路径", "说明"],
        [[a, b, c, d] for a, b, c, d in JAVA_APIS],
        widths=[0.75, 0.6, 2.9, 2.2],
        font_size=7.5,
        header_size=8.1,
        center_cols=[1],
    )
    h(doc, "5.8  Python 内部接口清单（18 个）", 2)
    table(
        doc,
        ["模块", "方法", "路径", "说明"],
        [[a, b, c, d] for a, b, c, d in PY_APIS],
        widths=[0.65, 0.6, 1.65, 3.5],
        font_size=7.9,
        header_size=8.2,
        center_cols=[1],
    )
    h(doc, "5.9  关键接口示例", 2)
    para(doc, "统一问答 POST /api/chat/send 的请求体（示例：带 docIds，系统自动走资料增强）：")
    code(doc, '{\n  "sessionId": 101,            // 可空：为空时自动新建会话\n  "docIds": [5, 9],             // 可选，1~5 篇；须为当前用户可读的个人资料或默认共享资料且 READY\n  "content": "Cache 有哪几种映射方式，各自有什么特点？",\n  "model": "deepseek-flash"       // 可空：使用用户设置/系统默认\n}')
    para(doc, "不传 docIds 或传空数组时即普通问答，例如 {\"sessionId\":101,\"content\":\"什么是TCP三次握手？\",\"model\":\"deepseek-flash\"}；同一个 /api/chat/send 会根据是否存在 docIds 自动选择通用问答或资料增强链路，无需前端传 mode。旧的 /api/docs/qa 仍按原 question/docIds 字段兼容。资料增强时响应 data 的主要字段（示例，省略长文本）：")
    code(doc, '{\n  "sessionId": 120, "messageId": 881,\n  "answer": "Cache 有直接映射、全相联映射……[1][3]。",\n  "sources": [{\n    "docId": 5, "docName": "机组--核心 --02.pdf",\n    "page": 5, "chunkIndex": 9, "snippet": "……",\n    "evidenceLevel": "直接依据", "version": "1.0",\n    "score": 0.81, "bm25": 16.2, "vector": 0.09, "rrf": 0.031, "rerank": 0.35,\n    "heading": "第二章 Cache", "content": "完整切片原文……"\n  }],\n  "knowledgePoints": ["Cache 映射方式", "直接映射", "组相联映射"],\n  "model": "deepseek-flash",\n  "confidence": 0.81, "confidenceLabel": "high",\n  "refused": false, "citationCoverage": 0.83,\n  "queryAnalysis": {\n    "originalQuery": "……", "rewrittenQuery": "……",\n    "intent": "概念理解", "keywords": ["……"],\n    "knowledgePoints": ["……"], "course": "计算机组成原理",\n    "chapter": "第二章 Cache", "matchedDocIds": [5], "usedLlm": true\n  }\n}')
    para(doc, "检索调试 /api/rag/debug 的常用字段：docIds、query、topK、useRewrite、useRerank、rrfK、bm25Weight、vectorWeight、exactWeight、chunkStrategy、chunkSize、chunkOverlap、model。响应包含 queryAnalysis、config、results[]（bm25/vector/exact/rrf/rerank/finalScore 及对应排名）与 timingsMs。")
    h(doc, "5.10  错误处理与提示规范", 2)
    table(
        doc,
        ["错误 / 场景", "标准提示或处理"],
        [
            ["参数缺失 / 格式非法 / 越界", "参数不合法（Python FastAPI 422 也统一转换）"],
            ["未登录 / 令牌过期", "HTTP 401 {code:0,msg:\"用户未登录\"}；前端清理登录态并跳转登录页"],
            ["无权访问资源 / 非管理员", "无权访问该资源 / 无权限的相应 msg"],
            ["文档未 READY 就问答", "文档未解析完成，请稍后再试"],
            ["文档不存在 / 会话不存在 / 记录不存在", "对应业务文案"],
            ["Python 查询无索引", "文档不存在（HTTP 200 + code=0）"],
            ["模型名格式非法 / 上游不接受", "模型名不合法… / 模型不可用，请检查模型名称或上游返回的可读提示"],
            ["模型超时 / 网络异常 / 未配置 Key", "AI 服务繁忙，请稍后再试"],
            ["模型返回内容为空 / 不是合法 JSON", "内容生成失败，请重试；JSON 解析失败会补一次严格重试"],
            ["文档解析失败 / 扫描版 PDF / 加密 PDF", "文档解析失败，请更换文件后重试 / 扫描版 PDF 无有效文本，建议使用文字版 / 文档已加密…"],
            ["未知异常", "未知错误（服务端记录堆栈）"],
        ],
        widths=[2.0, 4.3],
        font_size=8.6,
    )

    # ------------------------------------------------------------------ 6
    h(doc, chapters[5], 1, new_page=True)
    h(doc, "6.1  数据归属与关系", 2)
    para(doc, "MySQL 的 studymate 库由 Java 独占；Python 不连 MySQL。Python 只管理自己的本地索引目录 data/store/{docId}.json。两边通过 docId 关联；Java 在资料删除、元数据修改、解析入库等时通过 Feign 调用 Python 进行同步。")
    code(doc, "user 1 ── N chat_session 1 ── N chat_message\nuser 1 ── N doc 1 ── N favorite（当前只收藏资料）\nuser 1 ── N knowledge_point / study_record / generate_record / answer_feedback / rag_sample / eval_sample / model_setting\nuser 1 ── N generate_record 1 ── N exercise_feedback（按 record_id + no）\nuser 1 ── N community_post 1 ── N community_comment\nuser 1 ── N community_post_like / community_comment_like / doc_feedback\ndoc 1 ── N community_post（resource，doc_id 指向个人资料）\ndoc 1 ── N doc_feedback（默认共享资料纠错）\n\nPython 本地 JSON：data/store/{docId}.json（docId 与 doc.id 对应）")
    h(doc, "6.2  数据表总览（19 张）", 2)
    table(
        doc,
        ["表", "用途", "关键字段 / 约束"],
        [
            ["user", "用户账号、角色与封禁状态", "id, username(unique), password(BCrypt), nickname, email, major, grade, avatar, role(USER/ADMIN), banned(0正常/1封禁)"],
            ["chat_session", "问答会话", "id, user_id, title, create_time, update_time"],
            ["chat_message", "会话消息", "id, session_id, role(user/assistant), content, sources(JSON), knowledge_points(JSON), model, confidence, refused, query_analysis(JSON)"],
            ["knowledge_point", "用户提问中抽取的知识点（每次一行）", "id, user_id, name, create_time"],
        ["doc", "课程资料记录（个人 / 默认共享）", "id, user_id, is_shared(0 个人 / 1 共享), file_name, course, chapter, version, file_type, storage_path, status(PARSING/READY/FAILED), summary, knowledge_points, chunk_count"],
            ["generate_record", "练习题/总结/建议生成记录", "id, user_id, type(exercise/summary/advice), knowledge_point, item_count, content(JSON), title"],
            ["exercise_feedback", "练习题逐题掌握反馈", "id, record_id, user_id, no, is_mastered(0/1)，record_id+no 唯一"],
            ["study_record", "学习流水（通用问答、资料增强问答、出题、总结、建议）", "id, user_id, record_type(question/doc_qa/exercise/summary/advice), ref_id, title, brief, create_time"],
            ["model_setting", "每用户模型设置", "user_id(PK), model, base_url, api_key(AES-GCM 密文), update_time"],
            ["answer_feedback", "回答反馈 / badcase", "id, message_id, user_id, rating(useful/useless), reason, correction, status, admin_note；message_id+user_id 唯一"],
            ["favorite", "资料收藏", "id, user_id, doc_id；user_id+doc_id 唯一"],
            ["rag_sample", "检索调试样本查询", "id, user_id, name, query, doc_ids(JSON), config(JSON), create_time"],
            ["eval_sample", "课程问答评测样例", "id, user_id, question, expected_doc_id, expected_keywords(JSON), expected_answer, answerable(0/1), category"],
            ["community_post", "社区帖子（提问 / 资料分享）", "id, user_id, post_type(question/resource), title, content, doc_id, like_count, comment_count, share_count, download_count, visibility(PUBLIC/PRIVATE)"],
            ["community_comment", "社区评论 / 回答 / AI 回答", "id, post_id, user_id(AI 为 NULL), comment_type(user/ai), content, ai_model, like_count"],
            ["community_post_like", "帖子点赞", "id, post_id, user_id；post_id+user_id 唯一"],
            ["community_comment_like", "评论点赞", "id, comment_id, user_id；comment_id+user_id 唯一"],
            ["doc_feedback", "默认共享资料纠错反馈", "id, doc_id, user_id, category, content, page_no, status, admin_note, create_time, update_time"],
            ["content_report", "社区帖子/评论举报与管理员审核", "id, reporter_id, target_type(POST/COMMENT), target_id, target_post_id, target_user_id, target_title, target_excerpt(TEXT 完整快照), reason, detail, status(PENDING/REMOVED/IGNORED), admin_note, handler_id, create_time, handle_time"],
        ],
        widths=[1.0, 1.85, 3.45],
        font_size=7.9,
        header_size=8.3,
    )
    h(doc, "6.3  关键 JSON 字段结构", 2)
    para(doc, "chat_message.sources 存的是资料增强问答来源数组（对应 SourceVO）；chat_message.query_analysis 存查询理解结果；generate_record.content 随 type 不同存 exercises / summary+keyPoints / advice+plan。")
    code(doc, '// sources[]（每项对应一次检索结果；chunkIndex 为切片 i）\n{\n  "docId": 5, "docName": "机组--核心 --02.pdf", "page": 5, "chunkIndex": 9,\n  "snippet": "≤200 字摘要", "content": "完整切片文本",\n  "evidenceLevel": "直接依据", "version": "1.0",\n  "score": 0.81, "bm25": 16.2, "vector": 0.09, "rrf": 0.031, "rerank": 0.35,\n  "heading": "第二章 Cache"\n}\n\n// query_analysis\n{"originalQuery":"...", "rewrittenQuery":"...", "intent":"概念理解",\n "keywords":["..."], "knowledgePoints":["..."], "course":"...", "chapter":"...",\n "matchedDocIds":[5], "usedLlm":true}')
    h(doc, "6.4  本地索引文件结构", 2)
    para(doc, "data/store/{docId}.json 由 Python 独占，一个 docId 对应一个 JSON 文件。写入采用临时文件 + os.replace，避免半写坏文件；删除资料时同步清理该文件与内存 token 缓存。")
    code(doc, '{\n  "docId": 5, "docName": "机组--核心 --02.pdf", "fileType": "pdf",\n  "title": "计算机组成原理 第二章 Cache", "userId": 2,\n  "chunkCount": 41,\n  "chunks": [{"i": 0, "page": 1, "text": "……", "heading": "第二章 Cache"}],\n  "summary": "……", "knowledgePoints": ["Cache 映射方式", "……"],\n  "course": "计算机组成原理", "chapter": "第二章 Cache", "version": "1.0",\n  "fullText": "……", "chunkStrategy": "structure", "createdAt": "2026-12-25 15:00:00"\n}')
    h(doc, "6.5  一致性与生命周期", 2)
    bullets(doc, [
        ("上传：", "先写 doc 记录（PARSING）并落盘原始文件；异步解析成功后 updateParseResult 置 READY、写入摘要/知识点/块数；失败置 FAILED 并写失败原因。前端轮询详情。"),
        ("解析：", "Python 写索引 JSON 后才返回成功；Java 收到成功后才置 READY。若 Java 写库失败或中途异常，可能出现索引有但 DB 未 READY 的情况，可通过重试/重建恢复。"),
        ("元数据：", "保存资料元数据先更新 MySQL，再调用 /rag/meta 同步本地索引；同步失败不影响数据库更新，日志记录告警（最终一致）。"),
        ("删除：", "Java 删除 doc、收藏关系、原始文件，并异步调用 /doc/delete 清理向量索引；Python 端幂等，重复删除也成功。"),
        ("反馈：", "answer_feedback 对 message_id+user_id 唯一；重复提交同一条消息的反馈会更新评分/原因并重置为 OPEN。"),
        ("评测数据：", "eval_sample 与 rag_sample 由用户独立维护；评测运行结果当前不持久化到数据库，仅在前端展示与导出 CSV。"),
    ])

    # ------------------------------------------------------------------ 7
    h(doc, chapters[6], 1, new_page=True)
    h(doc, "7.1  RAG 主链路", 2)
    figure(doc, "rag-flow.png", "图 7-1  RAG 问答链路：查询理解 → 三路召回 → RRF/重排 → Top-K 证据 → 生成 → 引用校验 → 置信度与学习闭环", 16.0)
    para(doc, "链路实现的入口是 app/services.qa_docs → app/rag.qa_docs。请求参数（docIds、question、history、topK、模型配置等）通过 Pydantic CamelModel 校验；docIds 超过 5 篇、问题超过 2000 字等返回“参数不合法”。")
    h(doc, "7.2  文档解析与结构感知分块", 2)
    bullets(doc, [
        ("PDF：", "pypdf 逐页抽取文本，保留页号（page）；空页跳过；加密 PDF 会尝试空口令解密，若仍无法解密返回“文档已加密…”。"),
        ("DOCX：", "python-docx 读取段落与表格；识别段落样式为 Heading / 标题 的文本，并在解析文本中加上 Markdown # 级别，供结构分块建立标题路径。Word 无可靠页码，page 为 null。"),
        ("DOC：", "寻找本机 LibreOffice（soffice）并转 docx 再解析；找不到或转换失败时返回标准失败提示。"),
        ("校验：", "有效文本少于 40 字时按扫描版/空文档处理；PDF 返回“扫描版 PDF 无有效文本，建议使用文字版”。格式限定 pdf / doc / docx。"),
    ])
    para(doc, "分块默认大小 700 字、重叠 120 字（可在 .env 或 /rag/reindex、调试台指定）。结构感知算法如下：")
    numbered(doc, [
        "_units_with_heading 按行扫描：Markdown #、第X章/节、中文数字序号、阿拉伯数字小标题、Chapter/Section 等被识别为标题；维护标题层级栈，生成当前标题路径（如“第二章 Cache > 2.1 直接映射方式”）。",
        "普通行按空行/标题切换聚合为段落单元；遇到标题或换标题时 flush 当前块，尽量不跨章节。",
        "超长单元用句末标点二次拆分；当前块超出 size 时先 emit，再把前一块尾部 overlap 字作为下一块开头（不把标题前缀当正文重叠）。",
        "块文本带有【标题路径】前缀，并保存 page、i（块序号）、heading；空文件/空块不写入。",
    ])
    para(doc, "除 structure 外，chunk_pages_structured 还支持 paragraph（段落聚合 + 句末回退）和 fixed（严格字符窗口）策略，用于调试台预览/实验；默认索引采用 structure。当前界面的“索引重建”按钮使用 stored 策略，只重建已入库切片；Python /rag/reindex 支持显式 strategy。")
    h(doc, "7.3  查询理解（Query Understanding）", 2)
    para(doc, "analyze_query(question, history, doc_ids) 优先调用大模型输出 JSON：rewrittenQuery、intent（概念理解/对比辨析/计算求解/应用分析/事实查询）、keywords（2~8 个）、knowledgePoints（1~3 个）。调用参数可使用当前用户配置的模型、地址与密钥；失败时记录 warning 并回退规则。")
    bullets(doc, [
        "规则兜底：根据“区别/对比/计算/应用/什么是/为什么”等词判断意图；用 knowledge.heuristic_points 抽取关键词与知识点。",
        "指代消解：当问题含“它/这个/上述/该/此”等指代且存在上一轮用户消息时，把历史问题拼入 rewrittenQuery；模型可用时会处理得更自然。",
        "课程/章节识别：对 query+rewritten 的词项与所选资料的 title、docName、course、chapter、knowledgePoints 做匹配，取最高分文档的 course/chapter（若只有统一课程/章节则直接使用）。返回 matchedDocIds。",
        "历史长度：Java 传入最近 12 条消息，Python 使用最近 8 条；去掉与当前问题相同的最后一条用户消息；只把 user/assistant 角色放入上下文。",
        "用于检索的查询是原问题 + 改写问题（若不同）的双查询；它们分别参与三路召回与平均。",
    ])
    h(doc, "7.4  三路召回、RRF 与重排", 2)
    para(doc, "app/vectorstore.py 的 search_many 在指定 docIds 的切片上计算三路分数。默认 RRF k=60，三路权重各 1.0；权重为 0 等价于关闭该通道。")
    table(
        doc,
        ["通道", "计算 / 作用"],
        [
            ["BM25 稀疏", "对原查询与改写查询分别计算 BM25 后取平均。k1=1.5、b=0.75；IDF=ln(1+(N-df+0.5)/(df+0.5))；查询词重复次数用 (1+ln qf) 加权。"],
            ["向量余弦", "将切片分词（拉丁词+数字+CJK 二元组+jieba 词）哈希到 2048 维（zlib.crc32(token)%dim），词项权重 (1+ln tf)*IDF；归一化后与同样构造的查询向量做余弦，并对多查询取平均。"],
            ["精确匹配", "归一化查询串若作为子串出现在切片中记为 1；否则按查询词项在标题/知识点/标题路径中命中 1.5、在正文中命中 0.6 的加权覆盖率，上限 1。"],
            ["RRF", "对 BM25、向量、精确三路分别按分数降序生成名次（仅正分进入排名）。rrfScore=Σ weight_c/(rrfK+rank_c)。"],
            ["本地重排", "词面覆盖 0.75 + 精确分 0.15 + 原查询短语命中 0.10；开启时 finalScore=0.65*(rrfScore/maxRRF)+0.35*lexicalScore；关闭时 finalScore=rrfScore。"],
        ],
        widths=[1.0, 5.3],
        font_size=8.5,
    )
    code(doc, "BM25(q,d) = Σ_t IDF(t) · tf(t,d)(k1+1) / [ tf(t,d)+k1(1-b+b·|d|/avgdl) ] · (1+ln qf(t))\nRRFscore = Σ_c weight_c / (rrfK + rank_c)\nfinal = 0.65 · (RRFscore / maxRRF) + 0.35 · lexical    （重排开启）\nlexical = 0.75·coverage + 0.15·exact + 0.10·phrase")
    para(doc, "排序时主键为 finalScore，降序；同分按 RRF 与索引顺序；默认按 (docId, 前120字去空白) 去重；三路都为 0 的片段在问答检索中不返回，避免资料完全无关时强行凑来源。调试台可使用 include_zero=True 观察零分候选。")
    h(doc, "7.5  答案生成、引用校验与拒答", 2)
    numbered(doc, [
        "取 Top-K（默认 4、上限 10）片段，构造带编号 [i]、文档名、页码、标题路径的资料块；同时带上最近对话（只用于理解指代）与查询改写/意图。",
        "系统 Prompt 要求：只依据资料；先用结论→讲解→例子组织（Markdown）；每个关键事实句末标注 [n]；资料不足直接说“根据当前资料无法确定”并说明缺什么；不输出资料外参考文献。",
        "citation_stats 用正则提取 [n]；保留 1≤n≤来源数的有效编号并记录；越界编号剔除并计 invalidCount；按句子（长度≥8）计算 citedSentences / sentenceCount = citationCoverage。",
        "若模型没有给出任何有效引用且不是拒答：追加“严格引用要求”后重试一次（temperature 略低）；仍无有效引用则返回拒答文本，refused=True。",
        "若模型明确说出资料不足（如“根据当前资料无法确定”），且有效引用覆盖率 <0.35 或没有有效引用，则 refused=True；若模型在完整讲解中仅对子问题说明资料未覆盖且覆盖率≥0.35，不误判整段拒答。",
        "拒答时答案统一保留“根据当前资料…”文本，前端不展示来源卡片；置信度≤0.25。",
    ])
    para(doc, "置信度公式：evidence = max(vector_score, min(1,bm25/12)*0.85, exact*0.9)；confidence = 0.60*evidence + 0.40*citationCoverage，取 0~1 两位小数；high≥0.72，medium≥0.45，否则 low。拒答时强制 low 且上限 0.25。该分数是检索证据与引用覆盖的启发式估算，不是概率意义上的正确率。")
    h(doc, "7.6  检索调试与可解释字段", 2)
    para(doc, "search_many 返回 Hit 时保留 bm25、vector、exact、rrf、rerank、score 及 rank_bm25/rank_vector/rank_exact/rank_final。rag.debug 将其序列化为 RagDebugHit，并返回 queryAnalysis、config、timingsMs。debug 流程可按 useRewrite 决定是否调用模型做查询理解；useRerank 控制本地重排；chunkStrategy 为 stored 时用已入库切片，其余策略基于 fullText 临时重建（page 为 null）。这些结果不回写索引。")
    h(doc, "7.7  评测指标定义", 2)
    table(
        doc,
        ["指标", "定义 / 实现"],
        [
            ["Recall@5 / Recall@10", "对每个有 ground truth 的有答案样例，在前 10 条结果中找首个相关片段（指定文档需匹配且命中任一关键词；未指定文档则按关键词）；rank≤5/10 记 1，否则 0；对样例取平均。"],
            ["MRR@10", "首个相关片段 rank 的倒数（无则 0），对样例取平均。"],
            ["nDCG@10", "rank≤10 时 DCG=1/log2(rank+1)，否则 0；按样例平均。"],
            ["答案关键词覆盖率（answerAccuracy）", "期望关键词出现在回答中的比例；无关键词时，有答案且未拒答记 1，否则 0。"],
            ["引用准确率", "answer 中 [n] 总数作分母；指向期望资料编号为正确（未指定期望资料时有效引用均正确）。"],
            ["句子级引用支持率", "对带引用的句子：去掉 [n] 后分词，与所引来源内容（全部引用来源正文拼接）计算 token 交集 / 句子 token 数；阈值 0.18 记支持，均值即支持率。"],
            ["拒答准确率", "无答案样本被拒答、有答案样本未被拒答记 1；总平均。"],
            ["答案忠实度（近似）", "复用句子级引用支持率，属于词面近似，不是 LLM-as-Judge。"],
            ["P95 延迟", "对每条样例的 RAG 问答耗时排序后取 95 分位数。"],
            ["学习工具结构合规", "题目题量≥1、结构字段齐全、选择题 4 选项；总结正文≥200字且要点≥3；计划 3~6 阶段、每阶段标题/详情完整、天数 1~14。"],
        ],
        widths=[1.55, 4.75],
        font_size=8.35,
    )
    para(doc, "评测请求支持一次运行多个 EvalExperiment。useQa 为 true 的实验会真实调用 RAG 问答；出于耗时与 Feign 360 秒读超时考虑，单次最多取前 6 条样例。检索消融可对最多 50 条样例毫秒级运行，最多 8 个实验。评测结果包含 experiments[]：name、config、retrieval、retrievalDetails、qa、costMs、totalCostMs。")
    h(doc, "7.8  性能特征（本机实测参考）", 2)
    bullets(doc, [
        "纯检索/调试（无改写）通常在 10~30 毫秒级完成；查询改写会增加约 1~2 秒模型调用。",
        "资料增强问答（真实 DeepSeek）通常 6~15 秒返回；出题/总结/建议类似。",
        "一次完整问答评测样例可能耗时 20~50 秒（包含查询理解、生成、评分），因此 EvalView 给出“慢”的提示并限制一次最多 6 条。",
        "学习工具抽检调用三次生成（出 3 题、总结、建议），本机约 30 秒。",
    ])

    # ------------------------------------------------------------------ 8
    h(doc, chapters[7], 1, new_page=True)
    h(doc, "8.1  资料管理与元数据", 2)
    para(doc, "资料上传成功后，doc 记录进入 PARSING，由 ThreadPoolTaskExecutor（core=2, max=3, queue=100）异步调用 Python /doc/parse。Java 先一次性读取 MultipartFile 字节，再写入 uploads 并用同一份字节发给 Python，避免 Tomcat 临时文件在 transferTo 后不可读。解析返回成功则写 summary、knowledge_points、chunk_count 并置 READY；失败置 FAILED 和原因。")
    bullets(doc, [
        "元数据 course/chapter/version 在 doc 表维护；上传时可填，详情可编辑；编辑后通过 /rag/meta 同步到本地索引（课程、章节、版本）。",
        "元数据参与了 query understanding 的课程/章节识别、调试台精确通道与来源版本标注；元数据为空时仍可正常工作，只是在界面与匹配上缺失标签。",
        "重试解析仅读取之前保存的原始文件；索引重建通过 Python 清理 token 缓存/重新载入；删除资料会清理收藏、本地文件与 Python 索引。",
    ])
    para(doc, "默认共享资料库（is_shared=1）：上传时由 scope=shared 指定且要求管理员；普通用户可读取详情、收藏、分块预览与 RAG 使用，所有写管理操作由 getManageableDoc 拒绝。上传者记为 user_id，但共享资料的归属不是个人所有权，任何 ADMIN 都可管理；普通用户上传 scope=shared 在服务层直接拒绝。列表 scope 参数在 DocMapper 中映射为 personal（本人且非共享）、shared（全部共享）、all（共享 + 本人非共享）。AnalyticsMapper.countReadyDocs 计算个人与共享的 READY 资料并集。删除共享资料通过 favorite 表中的 doc_id 清理所有用户收藏，再异步删除向量索引。")
    h(doc, "8.2  学习工具的数据流", 2)
    numbered(doc, [
        "Exercise/Summary 请求可选 docIds。GenerateServiceImpl.checkDocRefs 校验 1~5 篇、归属当前用户且 READY。",
        "Python services.exercise/summary 收到 docIds 后，以知识点为查询调用 search_many 取 Top 4 片段（长 480/500 字），拼进系统提示与用户提示，要求基于片段生成，不得编造资料未覆盖的内容。",
        "生成结果经 Java 的 AiResult 校验、结构清洗（题目数量/选项等）后写入 generate_record.content（JSON）；同时写 study_record 学习流水。",
        "练习题逐题反馈写入 exercise_feedback（record_id+no 唯一，重复提交覆盖）；学习分析据此计算薄弱点。",
    ])
    h(doc, "8.3  学情分析指标", 2)
    table(
        doc,
        ["指标", "实现 / 口径"],
        [
            ["提问总数", "chat_message 中当前用户 role='user' 的条数（通用问答与资料增强问答都算）。"],
            ["会话总数", "chat_session 当前用户行数。"],
            ["可用资料", "doc 中 status='READY' 且（is_shared=1 或 user_id=当前用户）的行数；共享资料计入所有用户。"],
            ["练习题", "generate_record 当前用户 type='exercise' 的 item_count 求和。"],
            ["活跃天数", "study_record 当前用户 create_time 的不同日期数。"],
            ["首次使用", "study_record 当前用户最早 create_time 的日期。"],
            ["提问趋势", "study_record 中 record_type in ('question','doc_qa')，按日期 count；前端补齐区间内零值日期。"],
            ["高频知识点", "knowledge_point 表当前用户按 name 分组 count，降序 limit top（1~50）；percent 为该项在返回 Top 项内的占比。"],
            ["薄弱知识点", "exercise_feedback 按 generate_record.knowledge_point 分组，掌握率=mastered/total；按掌握率升序取前 10。"],
            ["学习流水", "study_record 分页，可按 question/doc_qa/exercise/summary/advice 过滤。"],
        ],
        widths=[1.15, 5.1],
        font_size=8.6,
    )
    h(doc, "8.4  反馈与 badcase 闭环", 2)
    para(doc, "学生提交的 feedback 写入 answer_feedback（message_id+user_id 唯一）。FeedbackService 会先校验 messageId 存在、所属会话属于当前用户、且消息 role=assistant；rating 仅允许 useful/useless；reason 最长 255 字，correction 最长 1000 字。提交无用反馈时 status 重置为 OPEN；同一消息重复提交覆盖原记录。")
    para(doc, "AdminService 提供：用户列表、角色修改、badcase 列表（联表 user、chat_session，并用子查询取该回答前一条 user 消息作为原始问题）、状态/备注更新、反馈统计（总数/有用率/各状态数/失败原因分布）与系统信息（Python 健康、模型列表、RAG logs、运营计数）。管理员处理状态分为 OPEN / IN_PROGRESS / RESOLVED / IGNORED。")
    h(doc, "8.5  模型服务与日志", 2)
    para(doc, "AdminService.system() 每次实时调用 Python /health、/ai/models、/rag/logs 并聚合用户/资料/提问/学习记录数量。RAG 日志是 Python 进程内的 deque(maxlen=300)，记录 kind（qa/debug）、time、query 摘要、docs、hits、confidence、refused、model、costMs、rewrite/rerank/chunkStrategy 等；不包含密钥、密码或完整原文。重启 Python 后清空。")

    h(doc, "8.6  学习社区", 2)
    para(doc, "学习社区由 CommunityService + CommunityMapper + CommunityController 实现，数据全部在 MySQL；不新增 Python 接口。帖子分为 question（提问）与 resource（资料分享）两类，评论、帖子/评论点赞、分享计数、下载计数均按社区表存储。")
    table(
        doc,
        ["能力", "实现 / 权限规则"],
        [
            ["发帖", "POST /api/community/posts：标题 2~100 字，正文可选 ≤2000 字。question 帖无需附件；resource 帖必须选择当前用户自己的、非共享且 READY 的个人资料 docId。"],
            ["评论回答", "POST /posts/{id}/comments：任意登录用户可评论，1~1000 字，写入 community_comment.comment_type='user'，并递增 comment_count。"],
            ["作者选择 AI 回答", "POST /posts/{id}/ai-answer：仅 post.userId=当前用户，仅 question 帖，且每题只能有一条 AI 评论；调用 AiClient /ai/chat（普通 AI 问答，不经过 RAG 引用校验），使用提问者模型设置，保存为 comment_type='ai'，不参与作者/用户删除权限之外的编辑。"],
            ["点赞", "POST /posts/{id}/like 与 /comments/{id}/like 为切换式：存在则删除并 decrement，不存在则 insert 并 increment；帖子与用户评论可点赞；AI 评论明确拒绝点赞。"],
            ["分享", "POST /posts/{id}/share 只递增 share_count；前端复制 /community?post=ID 链接。打开链接时 CommunityView 读取 route.query.post 并加载详情。"],
            ["资料下载", "GET /posts/{id}/download：仅 resource 帖；校验原个人资料 READY 且文件存在后，递增 download_count 并返回二进制流（Content-Disposition attachment）。"],
            ["删除", "帖子作者或 ADMIN 可删帖；评论者、帖主或 ADMIN 可删评论。删帖按 comment_like → comment → post_like → post 顺序级联，删评论先清理该评论点赞并递减 comment_count；删个人资料时 CommunityService.removeResourcePostsByDoc(docId) 会下架对应资源帖。"],
            ["并发与计数", "toggle 使用唯一键 (post_id,user_id)/(comment_id,user_id)；计数字段用 GREATEST(x-1,0) 防止负数；带 @Transactional 的写操作保证 liked 计数、评论插入/删除与计数字段一致。"],
        ],
        widths=[1.25, 5.2],
        font_size=8.4,
    )
    para(doc, "社区列表使用 PageHelper 分页，查询通过 LEFT JOIN user/doc 返回作者昵称、头像、附件名/类型/大小/状态，并用 EXISTS 子查询返回当前用户 liked 与 aiAnswered。详情接口在帖子基础上附带按“AI 回答优先、其余按时间升序”排列的 comments；评论 liked 同样按当前用户计算。普通用户、管理员均可使用社区用户端功能；管理后台的资料纠错、检索调试与评测另行校验角色。")

    h(doc, "8.7  个人主页与默认数据库纠错", 2)
    para(doc, "个人主页 MeView 不新增后端接口，而是并行聚合已有 API：analyticsApi.overview、userApi.profile、docApi.list(scope=personal)、docApi.list(scope=shared)、analyticsApi.records(question/doc_qa)、generateApi.records(exercise/advice/summary)。前端将 question 与 doc_qa 记录合并按时间倒序，记录分页页签切换；默认数据库只读展示并复用 DocFeedbackModal 提交纠错。")
    para(doc, "资料纠错与回答反馈是两套独立数据：回答反馈写入 answer_feedback（针对 assistant 消息的答案 / 引用质量），默认数据库纠错写入 doc_feedback（针对共享资料原文）。DocFeedbackService 限制仅 is_shared=1 的资料可被反馈，category 必须为内容错误 / 表述不清 / 内容缺失 / 资料过时 / 其他；content 1~1000 字，pageNo 0~10000 可选；管理员可按 OPEN / IN_PROGRESS / RESOLVED / IGNORED 更新状态并填写 adminNote。")
    table(
        doc,
        ["接口", "权限", "行为"],
        [
            ["POST /api/doc-feedback", "所有登录用户", "校验共享资料与字段后写入 doc_feedback，初始 status=OPEN。"],
            ["GET /api/admin/doc-feedback", "ADMIN", "联表 doc/user 返回 500 条以内按时间倒序的纠错反馈 VO。"],
            ["PUT /api/admin/doc-feedback/{id}", "ADMIN", "校验状态枚举与备注长度，更新 status/admin_note。"],
        ],
        widths=[1.9, 0.85, 3.7],
        font_size=8.6,
    )
    para(doc, "资料纠错反馈管理现在作为「反馈运营」页面（/admin）的「资料纠错」页签内嵌于 AdminView 中，由 AdminDocFeedbackView 组件负责列表、统计、状态筛选与处理弹窗；页面仅 ADMIN 可用（AdminView 路由 meta.admin=true、AppShell 管理后台分组、DocFeedbackService 的 requireAdmin 三层一致）。旧地址 /admin/doc-feedback 重定向到 /admin?tab=docFeedback，后台不再单独占菜单或页面。管理员修正资料本身通过共享资料库管理页 /admin/shared-library 完成，复用默认共享资料库的元数据、重试解析、索引重建、删除/重新上传能力；doc_feedback 保存用户反馈与处理记录，不自动改资料内容。")

    # ------------------------------------------------------------------ 9
    h(doc, chapters[8], 1, new_page=True)
    h(doc, "9.1  安全设计", 2)
    bullets(doc, [
        ("认证：", "JWT（默认 7 天）经 token 请求头传递；拦截器解析失败返回 401；前端自动清理登录态。"),
        ("口令：", "BCrypt 哈希；登录、改密都通过哈希比较，不存明文。"),
        ("模型密钥：", "AES-GCM 加密后入库；页面只显示掩码；请求用户模型配置时不回写。"),
        ("权限：", "资料/会话/记录/反馈/收藏/评测均按 userId 校验归属；/api/admin/** 通过 requireAdmin 校验角色；RagService 与 EvalService 所有公开方法也调用 requireAdmin，普通用户不能访问检索调试与评测；管理员不可取消自己的管理员角色。"),
        ("社区权限：", "所有已登录用户可发帖、评论、点赞、分享、下载和请 AI 回答（仅帖子作者本人对提问帖）；只能分享自己的非共享 READY 个人资料；删除帖子需作者或 ADMIN；删除评论需评论者、帖主或 ADMIN；AI 评论不能点赞、不能重复生成，提问者可删除后重新选择。"),
        ("输入校验：", "用户名 3~20 位字母数字下划线，密码 6~20 位；问答 ≤2000 字；资料 1~5 篇；Top-K 上限；文件扩展名与 20MB 大小限制；头像只接受 JPG/PNG/WebP/GIF（按文件头判定）。"),
        ("内容安全：", "前端 Markdown 由 DOMPurify 白名单净化；系统 Prompt 约束 RAG 只能引用给定资料；引用编号越界会被清除，无有效引用会重试/拒答；文件上传只作为文本解析，不执行。"),
    ])
    callout(doc, "当前安全边界：",
            "JWT 密钥、数据库口令、演示账号口令和 .env 默认配置属于演示/本地设置；正式上线前必须轮换并改为环境变量/密钥管理。系统当前未实现跨域 CORS 精细策略、细粒度 RBAC、审计日志防篡改、病毒扫描与 OCR；这些是后续加固项。",
            tone="warn")
    h(doc, "9.2  输入与运行限制", 2)
    table(
        doc,
        ["限制项", "值 / 位置"],
        [
            ["单文件大小 / 请求大小", "20MB（Spring multipart）"],
            ["支持格式", "pdf / doc / docx；扫描版 PDF 无有效文本会失败"],
            ["单次资料增强问答资料数 / 问题长度", "1~5 篇 / ≤2000 字"],
            ["分块大小 / 重叠", "120~3000 字 / 0~900 字且 overlap<size（默认 700 / 120）"],
            ["Top-K", "问答默认 4、最高 10；调试 1~20；评测 topK 1~20"],
            ["RRF k / 三路权重", "1~1000 / 0~10（默认 60 / 1,1,1）"],
            ["对话历史", "Java 取最近 12 条，Python 最多用 8 条"],
            ["评测样例数", "一次请求 1~50；含 useQa 时最多取前 6 条；最多 8 个实验"],
            ["模型超时", "普通 60s；长生成 75s；知识点/查询理解 25s；Feign 读 360s"],
            ["社区帖子 / 评论", "标题 2~100 字，正文 ≤2000 字；评论 1~1000 字；每帖 AI 回答最多 1 条；AI 回答仅提问者本人可触发。"],
            ["资料分享 / 下载", "仅本人非共享 READY 个人资料可分享；同一资料同时最多 1 条资源帖；下载原文件最大仍受上传的 20MB 限制。"],
            ["资料纠错", "category 5 种；content 1~1000 字；pageNo 0~10000 可选；status 仅 OPEN/IN_PROGRESS/RESOLVED/IGNORED；adminNote ≤1000 字。"],
            ["文件上传保存", "StudyMate/uploads/{时间戳}_{原文件名}"],
            ["本地索引存储", "每个 docId 一个 JSON（data/store）"],
        ],
        widths=[2.2, 4.0],
        font_size=8.4,
    )
    h(doc, "9.3  可靠性与降级", 2)
    bullets(doc, [
        "查询理解、知识点抽取、文档摘要都有规则/截断兜底；模型不可用不会让问答链路在“预处理”阶段整体崩溃（除非生成必须调用模型）。",
        "JSON 生成类接口（出题/总结/建议）先尝试解析；失败会追加“只输出 JSON”重试一次；仍失败则返回内容生成失败。",
        "RAG 引用失败先严格重试；仍无有效引用则拒答；无检索命中时直接拒答，不调用模型编造。",
        "外部模型失败会重试（LLM_MAX_RETRIES + 1 次）；模型名错误不重试，返回具体模型不可用提示。",
        "索引写入使用临时文件 + os.replace 原子替换；Feedback 使用数据库唯一键 upsert。",
        "性能退化点：QA 评测串行调用模型，单次耗时较长；可通过减少样例、先做检索消融、使用更快模型来缓解。",
    ])
    h(doc, "9.4  备份与恢复建议", 2)
    bullets(doc, [
        "备份顺序：MySQL studymate 库 → StudyMate/uploads → studymate-ai/data/store → .env（单独加密保存）。",
        "一致性：恢复时先恢复 MySQL 与 uploads，再恢复 data/store；若索引不一致，可对每篇资料执行“索引重建”或重新上传解析。",
        "不要只备份 MySQL：资料原文在 uploads，检索索引在 data/store，两者缺失会导致 READY 记录实际无法问答。",
        "演示/测试前可使用独立用户或独立数据库，避免污染正式学习记录与反馈数据。",
    ])

    # ------------------------------------------------------------------ 10
    h(doc, chapters[9], 1, new_page=True)
    h(doc, "10.1  测试策略", 2)
    para(doc, "测试分为四层：离线单元测试（不调用模型）、原有接口自测（进程内 TestClient）、真实大模型 HTTP 联调、无头浏览器 UI 冒烟。所有测试均为当前项目脚本或开发期临时脚本；脚本中的真实模型调用费用由测试环境承担。")
    table(
        doc,
        ["层级", "内容 / 命令", "结果"],
        [
            ["Python 离线单测", "python tests\\rag_unit_test.py", "22 项通过，0 失败：结构分块、三路检索/RRF/重排、引用校验、置信度、评测指标。"],
            ["Python 原有自测", "python tests\\selftest.py --skip-llm", "23 项通过，0 失败：P1/P2/P4/P3 参数、P5 幂等、P6~P9 参数校验等。"],
            ["Java 构建", "mvn package -DskipTests（需先停止服务以释放 jar）", "编译、打包通过，生成 StudyMate-0.0.1-SNAPSHOT.jar。"],
            ["前端构建", "npm run build", "Vite 构建通过，dist 资源生成。"],
            ["真实模型联调", "登录、调试、资料上传/重试、RAG、追问、出题/总结、评测、反馈/管理、社区作者 AI 回答", "接口返回 code=1；RAG 返回来源/置信度/引用；社区 AI 回答真实生成并保存。"],
            ["社区与纠错联调", "两个普通用户 + 管理员：发提问帖、评论、点赞、作者 AI 回答、非作者拒绝、分享、个人资料上传/分享/下载、默认资料纠错", "均通过；删除帖子与删除个人资料后的关联清理符合预期。"],
            ["UI 冒烟", "无头 Edge 实际登录，访问用户端、学习社区、个人主页、资料纠错与管理员页面；普通用户直访管理地址", "页面加载无 console 异常；普通用户直访管理地址被重定向；管理员同时看到用户端与管理后台。"],
        ],
        widths=[1.05, 2.6, 2.6],
        font_size=8.35,
    )
    h(doc, "10.2  测试用例矩阵（摘要）", 2)
    table(
        doc,
        ["场景", "关键验证点", "结果"],
        [
            ["资料上传与解析", "课程/章节/版本进入 doc；Word 标题样式生成结构路径；分块统计与 READY 状态正确；重试、删除可清理文件/索引", "通过（含专门 DOCX 上传验证）"],
            ["默认共享资料库与权限收口", "共享资料只能在管理后台 /admin/shared-library 增删改查；/docs?scope=shared 对管理员和普通用户均只读，可查看/收藏/纠错/问答；普通用户直访管理路由被重定向；管理员在 /docs?scope=shared 无上传、无编辑、无删除，详情输入禁用；管理员在管理页可上传、保存元数据、重建、重试、删除", "通过（API + 无头浏览器）"],
            ["对话复制按钮", "用户问题与系统回答下方各有复制按钮；复制内容与原文一致；点击后提示成功并短暂显示“已复制”", "通过（真实鼠标点击 + 读取剪贴板）"],
            ["统一问答与资料搜索", "前端无模式切换；/api/chat/send 无 docIds 返回普通回答、带 docIds 自动返回 sources/confidence/queryAnalysis；同一会话连续两轮；资料面板按 Cache/第二章/不存在关键词筛选；选中后显示资料增强；清空回到通用问答", "通过（真实大模型 + 无头浏览器）"],
            ["可用资料折叠与界面精简", "「可用资料」标题正确；收起后隐藏搜索/胶囊/知识点联想并写 localStorage，刷新后仍收起；点击展开恢复；带 docs 查询路由自动展开并选中资料；Community/RAG/Eval/Admin 的 hero 标题、eyebrow、说明小字均移除，按钮与统计/表单仍可操作；AdminView 显示五个页签；/admin/doc-feedback 重定向到 /admin?tab=docFeedback；侧栏只有一个反馈运营入口", "通过（无头 Edge，无 console 异常）"],
            ["社区举报与管理员审核", "用户可举报非本人的帖子/评论；不能举报自己、不能重复提交待审核举报；管理员列表、删除被举报内容、忽略举报；管理员不能直接删评论，只能经举报审核删除；帖子删除后其评论一并清理", "通过（API + 无头浏览器）"],
            ["用户信息修改与封禁", "管理员可修改昵称/邮箱/专业/年级；可封禁/解禁普通用户；被封禁用户登录失败、旧 token 返回 HTTP 401 且提示账号已被封禁；解禁后可正常登录；管理员不能封禁自己或 ADMIN", "通过（API + 无头浏览器）"],
            ["RAG 正常回答", "Top-K 来源、[n] 引用、置信度、查询理解、逐句溯源、来源版本与可信度", "通过（真实 DeepSeek）"],
            ["资料不足拒答", "无关问题不被硬答；refused=true、置信度低、前端不显示来源卡片", "通过（“如何制作红烧肉？”在计算机资料上被拒答）"],
            ["多轮追问", "最近历史参与查询改写（“它有哪些优点？”），问答沿用同一会话", "通过"],
            ["检索调试", "三路分数与排名、最终排序、参数/开关生效、样本保存/载入/删除", "通过"],
            ["评测", "3 条样例（2 有答案 + 1 无答案）检索消融 4 组均跑通；1 条完整问答评测指标齐全", "通过；问答评测单条约 46s（本机）"],
            ["学习工具", "基于 docIds 出题/总结，记录落库；3 个工具结构抽检全部通过", "通过"],
            ["反馈与 badcase", "无用反馈入库、管理员状态/备注更新、统计刷新、badcase 回流评测集", "通过"],
            ["用户与权限", "管理员列表、角色修改；非管理员不可访问管理端；不能取消自己的管理员", "通过（代码/接口验证）"],
            ["学习社区", "提问帖/资料分享帖；B 评论、B 点赞帖子、A 点赞评论；B 请 AI 回答被拒；A 请 AI 回答成功且只生成一条；AI 评论不可点赞；分享计数；资料下载为原文件；重复分享/分享共享资料被拒", "通过（API + 无头浏览器）"],
            ["个人主页与资料纠错", "个人数据库/默认数据库/记录页签；普通用户对默认数据库只读；可提交纠错；仅共享资料可反馈；管理员状态筛选/备注更新；删除个人资料时资源帖同步下架", "通过（API + 无头浏览器）"],
            ["界面与权限分离", "普通用户侧栏仅有用户端功能，直访 /admin、/admin/shared-library、/rag、/eval 被重定向；/admin/doc-feedback 重定向到 /admin?tab=docFeedback；普通用户调用 /api/rag/samples、/api/eval/samples、/api/admin/doc-feedback 被拒；管理员可访问", "通过（API + 路由守卫 + 无头浏览器）"],
            ["RAG 日志", "资料增强问答/检索调试后出现日志；字段含耗时/命中/置信度；重启后清空", "通过"],
        ],
        widths=[1.1, 3.8, 1.35],
        font_size=8.4,
    )
    h(doc, "10.3  已知限制与改进方向", 2)
    table(
        doc,
        ["限制", "影响", "建议 / 后续"],
        [
            ["向量为哈希 TF-IDF 余弦，不是神经 embedding", "语义泛化能力弱于 BGE-M3 等模型，可能对同义改写不敏感", "在 vectorstore.py 替换向量计算/接入向量库；保留同样接口与调试字段。"],
            ["重排为本地词面重排", "不能真正理解句间语义，仅按覆盖度等特征精排", "接入 BGE-Reranker / Cross-Encoder，保留开关。"],
            ["问答评测指标为代理指标", "关键词覆盖/句子支持率不等同于语义正确率与人工忠实度", "增加人工标注或 LLM-as-Judge，报告均值/置信区间与样本量。"],
            ["评测结果不持久化", "刷新后仅保留当前结果，无法回看历史实验", "新增 eval_run 表与历史页；保存配置、样例版本与结果 JSON。"],
            ["RAG 日志仅内存", "重启丢失，无法审计与长期统计", "持久化到日志表或文件，按天轮转并控制保留期。"],
            ["扫描 PDF 无 OCR", "图片式教材无法直接问答", "引入 OCR/Tika 等预处理，并对页图切分。"],
            ["社区治理仍以人工审核为主", "已具备举报、管理员审核、删除/忽略、封禁用户等能力；尚无敏感词过滤、自动识别或发帖频率限制", "后续可增加自动风险识别、限流与审核日志细分。"],
            ["`.doc` 依赖 LibreOffice", "未安装时 .doc 无法解析", "优先上传 PDF/DOCX；或在服务器统一安装并配置 soffice 路径。"],
            ["PDF 导出依赖浏览器打印", "不能服务端直接生成正式 PDF", "视需要引入 PDF 渲染（如 LibreOffice/Playwright）并处理中文字体。"],
        ],
        widths=[1.5, 2.35, 2.45],
        font_size=8.25,
    )

    # ------------------------------------------------------------------ 11
    h(doc, chapters[10], 1, new_page=True)
    h(doc, "11.1  日志与定位方法", 2)
    table(
        doc,
        ["日志/位置", "内容与用途"],
        [
            [".runtime\\logs\\ai.log / ai.err.log", "FastAPI/Uvicorn 输出、P1~P11 请求耗时、P4/P3 日志、LLM 调用重试/异常；Python traceback 在 err。"],
            [".runtime\\logs\\java.log / java.err.log", "Spring Boot 启动、请求日志、业务异常堆栈、Feign 调用失败。"],
            [".runtime\\logs\\web.log / web.err.log", "Vite 启动与构建错误。"],
            [".runtime\\services.json", "上次启动的 ai/java/web 进程 PID，用于停止脚本。"],
            ["浏览器 F12 Console / Network", "前端异常、请求状态、响应体；401 会触发跳转。"],
            ["MySQL 数据", "回答反馈、评测集、资料元数据、用户角色等持久化数据；必要时直接查询辅助排查。"],
        ],
        widths=[2.0, 4.3],
        font_size=8.5,
    )
    h(doc, "11.2  故障模式与处理", 2)
    table(
        doc,
        ["故障", "定位", "处理"],
        [
            ["Python 启动失败", "ai.err.log；.venv 不可用、依赖缺失、8000 被占用", "启动器会回落系统 Python；安装 requirements；停止占用进程；必要时删除损坏 .venv 后用 Python 3.12+ 重建。"],
            ["Java 启动失败", "java.err.log；MySQL 3306、账号口令、jar 被占用/缺失", "确认 MySQL；修改数据源配置；停止旧进程；重新 mvn package。"],
            ["Vite 页面 500/无法启动", "web.err.log；node_modules 缺失、端口冲突", "npm install；停止旧 node；重新启动。"],
            ["问答没有来源/总是拒答", "ai.log 中“P3 部分文档无索引”、confidence/refused；debug 台查看检索", "确认所选 docIds 属于 READY 且已在 store 中；选择更匹配的资料；检查分块/元数据/索引；必要时重试解析或重建。"],
            ["引用编号异常", "ai.log“严格重试后仍无有效引用，回退拒答”；模型输出", "更换更稳定的模型、降低 temperature；检查 Prompt 与来源块长度；系统会回退拒答保护。"],
            ["模型调用失败", "ai.err.log 的 LLM 报错（模型不支持、额度、网络、超时）", "用“模型设置→测试连接”验证；修正模型名/地址/密钥；清理无法用的个人设置恢复默认。"],
            ["评测过慢或失败", "ai.log evaluation 实验耗时；Feign 360s；样例数", "减少样例到 1~3 条；先运行检索消融；使用更快的模型；必要时调大读超时。"],
            ["AI 返回未知错误", "查看 Java 或 Python 堆栈；常见为列约束、空对象、类型不匹配", "修复字段默认值/数据库迁移；重新构建重启。示例：chat_message.refused NOT NULL 时，旧代码未设置会报列不能为空，已在实体默认值修复。"],
        ],
        widths=[1.25, 2.35, 2.7],
        font_size=8.1,
    )
    h(doc, "11.3  常用维护操作", 2)
    code(doc, ":: 查看三个端口\nGet-NetTCPConnection -LocalPort 8000,8080,5173 -State Listen\n\n:: 停止 / 启动\nD:\\桌面\\企业实践\\launcher\\stop-studymate.bat\nD:\\桌面\\企业实践\\launcher\\start-studymate.bat\n\n:: Python 离线 RAG 单测\ncd D:\\桌面\\企业实践\\studymate-ai\npython tests\\rag_unit_test.py\n\n:: 重建 Java 包（先停止服务）\ncd D:\\桌面\\企业实践\\StudyMate\n.\\mvnw.cmd clean package -DskipTests\n\n:: 重建前端\ncd D:\\桌面\\企业实践\\studymate-web\nnpm run build")
    para(doc, "若修改了提示词、检索逻辑、数据库结构或模型配置，建议依次：停止服务 → 应用数据库迁移（如需要）→ 编译/打包 → 启动 → 用测试账号执行一次“选中资料的智能问答 + 未选资料的智能问答 + 检索调试 + 快速消融”；确认日志无异常后再交付。")

    # ------------------------------------------------------------------ 12
    h(doc, chapters[11], 1, new_page=True)
    h(doc, "12.1  已解决的问题与设计取舍", 2)
    bullets(doc, [
        "把“RAG”从一句概念落成可操作链路：问题 → 改写 → 三路召回 → RRF/重排 → 证据 → 生成 → 引用校验 → 置信度/拒答 → 反馈/评测。",
        "保留课程学习场景的完整性：学习工具、掌握反馈、学习分析、资料收藏与导出，使 RAG 不只是问答，而是学习闭环的一部分。",
        "在无外部 embedding 服务的本机条件下，用哈希 TF-IDF 余弦作为可复现的向量近似，优先保证“零外部依赖、可解释、可调试”；这比伪装成 BGE 语义向量更诚实。",
        "评测口径尽量透明：明确区分自动代理指标与人工语义评判，并把限制写入文档与界面提示。",
        "面向真实课堂协作补充默认共享资料库：管理员维护公共资料、普通用户可读可用但不可改；同时在问题与回答下方提供一键复制，方便把学习内容带入笔记与作业草稿。",
    ])
    h(doc, "12.2  后续工作", 2)
    numbered(doc, [
        "真实语义向量：接入 BGE-M3 等 embedding 模型，保留现有 vector 字段的展示与 RRF；对比 Recall/MRR 提升。",
        "Cross-Encoder 重排：以 BGE-Reranker 等模型替换/补充本地词面重排；对比 nDCG 与延迟。",
        "评测体系：增加 eval_run 持久化、LLM-as-Judge 与人工标注（如准确率、忠实度、教学性），建立置信区间与显著性检验。",
        "OCR 与文档结构：扫描 PDF 的版面识别、表格/公式抽取、增量索引与版本管理。",
        "权限与安全：教师/助教角色、实验接口权限、持久化审计日志、敏感信息脱敏、上传文件扫描与限流。",
        "交互与可靠性：SSE 流式输出、后台任务队列（长评测异步执行）、数据库外键/事务一致性、配置中心与容器化部署。",
    ])
    h(doc, "12.3  结语", 2)
    para(doc, "智学伴在工程上已经形成“Vue3 + Spring Boot + FastAPI + MySQL + 本地索引/大模型”的完整可运行系统，在方法上覆盖了查询理解、混合检索、RRF、重排、引用约束、置信度与拒答，并配套检索调试、评测实验和反馈运营。系统当前适合作为本科毕业设计的可运行原型与实验平台；后续通过在 embedding、重排、评测与安全方面继续工作，可进一步接近真实教学场景的可用性要求。")

    # ------------------------------------------------------------------ 附录
    h(doc, chapters[12], 1, new_page=True)
    para(doc, "下表给出与本技术文档关系最密切的文件位置，便于二次开发时快速定位。")
    table(
        doc,
        ["文件 / 目录", "说明"],
        [
            ["studymate-ai/app/rag.py", "查询理解、RAG 问答主链路、引用校验、置信度、检索调试、分块预览、元数据同步、日志。"],
            ["studymate-ai/app/vectorstore.py", "本地索引、三路召回、RRF、重排、分块预览/重建。"],
            ["studymate-ai/app/evaluation.py", "检索/问答评测、消融实验、学习工具抽检。"],
            ["studymate-ai/app/textutils.py、parsing.py", "清洗、结构感知分块、PDF/DOCX/DOC 解析。"],
            ["studymate-ai/app/prompts.py、schemas.py", "Prompt 模板与 Pydantic 数据模型。"],
            ["studymate-ai/app/routers/rag.py、eval.py", "RAG 调试/评测相关路由。"],
            ["studymate-ai/tests/rag_unit_test.py", "离线 RAG 单测（22 项，不调用模型）。"],
            ["StudyMate/src/main/java/com/just/studymate/client/AiClient.java", "Java→Python 全部 Feign 调用签名。"],
            ["StudyMate/src/main/java/com/just/studymate/service/impl/DocServiceImpl.java", "资料上传/解析/问答/元数据/重试/重建/删除的主业务。"],
            ["StudyMate/src/main/java/com/just/studymate/service/RagService.java、EvalService.java", "检索调试与评测的 Java 编排。"],
            ["StudyMate/src/main/java/com/just/studymate/service/AdminService.java", "管理员、badcase、系统状态与日志聚合。"],
            ["StudyMate/src/main/java/com/just/studymate/service/CommunityService.java、DocFeedbackService.java", "学习社区、评论/点赞/AI 回答/资料分享下载；默认数据库纠错反馈与管理员处理。"],
            ["StudyMate/src/main/java/com/just/studymate/controller/CommunityController.java、DocFeedbackController.java", "社区 11 个接口与资料纠错用户接口；管理端资料纠错接口位于 AdminController。"],
            ["StudyMate/src/main/resources/mapper/*.xml", "MyBatis SQL 映射。"],
            ["StudyMate/schema/studymate.sql、upgrade-2026-12-rag.sql、upgrade-2026-12-shared-library.sql、upgrade-2026-12-community.sql", "全量建库与旧库迁移（含共享资料库、社区与资料纠错）。"],
            ["studymate-web/src/views/RagDebugView.vue、EvalView.vue、AdminView.vue、AdminDocFeedbackView.vue", "管理后台页面：检索调试、评测与实验、反馈运营、资料纠错。"],
            ["studymate-web/src/views/CommunityView.vue、MeView.vue", "学习社区（提问、评论、点赞、分享、下载）与个人主页（数据库、记录、纠错）。"],
            ["studymate-web/src/components/DocFeedbackModal.vue", "默认数据库纠错反馈弹窗，DocsView 与 MeView 复用。"],
            ["studymate-web/src/views/ChatView.vue、DocsView.vue", "RAG 问答与资料库的交互增强。"],
            ["studymate-web/src/components/SourceList.vue、SentenceTrace.vue、ChunkPreviewPanel.vue", "来源卡片、逐句溯源、分块对比组件。"],
            ["studymate-web/src/api/index.js", "前端全部接口封装与统一拦截器。"],
            ["docs/RAG改造说明.md", "与提纲对应的改造清单、边界说明与验证摘要。"],
            ["docs/智学伴StudyMate-使用说明.docx、技术文档.docx", "本项目交付的两份 Word 文档（同时提供 PDF 版本）。"],
        ],
        widths=[2.75, 3.55],
        font_size=8.1,
    )
    h(doc, "附录 B  配置与命令速查", 1, new_page=True)
    table(
        doc,
        ["目的", "命令 / 配置"],
        [
            ["启动（含浏览器）", "launcher\\start-studymate.bat"],
            ["仅启动服务", "& 'D:\\桌面\\企业实践\\launcher\\launch-studymate.ps1' -NoBrowser"],
            ["停止服务", "launcher\\stop-studymate.bat"],
            ["服务地址", "前端 5173；Java 8080；Python 8000；Swagger 8000/docs"],
            ["Python 健康检查", "GET http://127.0.0.1:8000/health"],
            ["RAG 离线单测", "cd studymate-ai; python tests\\rag_unit_test.py"],
            ["原有自测（跳过模型）", "cd studymate-ai; python tests\\selftest.py --skip-llm"],
            ["重建 Java（先停服务）", "cd StudyMate; .\\mvnw.cmd clean package -DskipTests"],
            ["重建前端", "cd studymate-web; npm run build"],
            ["旧库迁移", "见第 3.4 节；本机已执行 rag、shared-library、community 三个增量脚本"],
            ["重启后 RAG 日志为空", "预期行为：日志在 Python 内存中，重启清空"],
        ],
        widths=[1.7, 4.4],
        font_size=8.6,
    )
    para(doc, "—— 文档结束 ——", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, before=18)

    return doc


def generate(page_map=None):
    doc = build(page_map)
    out = HERE / "智学伴StudyMate-技术文档.docx"
    doc.save(out)
    print("saved", out)
    return out


if __name__ == "__main__":
    generate()
