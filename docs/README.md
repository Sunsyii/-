# 智学伴 StudyMate · 文档目录

本目录保存毕业设计交付的两份正式文档（Word 与 PDF 双版本）以及生成脚本、图片素材。

## 正式文档

| 文档 | Word | PDF | 内容 |
|---|---|---|---|
| 使用说明 | `智学伴StudyMate-使用说明.docx` | `智学伴StudyMate-使用说明.pdf` | 面向学生、教师/助教、管理员：启动登录、统一智能问答（可选资料增强、资料搜索、复制）、个人/默认数据库、管理后台共享资料库、学习工具、学习分析、学习社区、个人主页、资料纠错、管理后台分离、运维与演示路线。共 49 页（含封面与目录）。 |
| 技术文档 | `智学伴StudyMate-技术文档.docx` | `智学伴StudyMate-技术文档.pdf` | 面向开发者与评审：总体架构、技术栈、部署配置、前后端设计、统一问答与资料搜索、可折叠「可用资料」、19 张表、74 个 Java 接口与 18 个 Python 接口、RAG 算法、共享资料库、合并后的反馈运营、社区举报审核与追溯、帖子可见性与用户封禁、学习社区、个人主页、管理权限、评测指标、安全与测试。共 48 页。 |

两份文档的目录页码为实际 PDF 页码；Word 中使用标题样式，可在“视图 → 导航窗格”跳转。

## 配套素材与脚本

- `images/`：文档中使用的界面截图、系统架构图、RAG 流程图。
- `draw_diagrams.py`：用 Pillow 生成架构图与 RAG 流程图。
- `docx_common.py`：Word 排版公共函数（中文样式、表格、代码块、页眉页脚、目录）。
- `build_manual.py` / `build_tech.py`：两份文档的生成脚本。
- `update_toc_pages.py`：首轮 PDF 转出后，按实际页码回填目录，再重建 Word/PDF。
- `toc_pages_use.json` / `toc_pages_tech.json`：目录页码映射。

## 重新生成（可选）

```powershell
cd D:\桌面\企业实践\docs

# 1. 生成 Word（使用已存在的目录页码映射）
python build_manual.py
python build_tech.py

# 2. 用 Word / WPS 或 LibreOffice 将 DOCX 转为 PDF 后，更新目录页码映射
python update_toc_pages.py

# 3. 如页码有变化，再执行一次 build，并重新转 PDF
```

> 注意：`toc_pages_*.json` 是两轮生成的中间产物。首次生成若不使用映射，目录显示为“—”；转 PDF 并运行 `update_toc_pages.py` 后重建即可得到真实页码。本目录中的两份正式文档已完成回填和版式检查。

更详细的改造清单与已知边界见项目根目录 `RAG改造说明.md`。
