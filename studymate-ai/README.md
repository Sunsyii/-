# 智学伴 StudyMate · Python AI 服务（FastAPI）

Java ↔ Python 内部接口 **P1~P9** 的唯一实现，契约见《智能学习助手-接口文档》**v2.2** 第 6 节。
本服务只做三件事：**模型调用、文档解析/向量化、RAG 检索**；不连 MySQL、不存任何业务数据。

```
Vue3 前端 ──HTTP──▶ Spring Boot(:8080) ──OpenFeign──▶ FastAPI(本服务 :8000) ──▶ DeepSeek
                        业务+MySQL                      解析/检索/Prompt
```

---

## 1. 快速开始

```bat
:: 方式一：双击（推荐）
start.bat

:: 方式二：命令行
cd 企业实践\studymate-ai
.venv\Scripts\python.exe run.py
```

启动后：

- 服务地址：`http://localhost:8000`（与 Java `application.yml` 的 `python.base-url` 一致，Java 零改动）；
- 接口文档（Swagger）：`http://localhost:8000/docs`；
- 探活：`http://localhost:8000/health`。

首次在新机器上部署时安装依赖：

```bat
python -m venv --system-site-packages .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

> `requirements.txt` 里的 `jieba` 是**可选**依赖（装了中文检索更准，不装也能跑，代码会自动退化成字符二元组）。

## 2. 配置（`.env`，不硬编码）

| 变量 | 默认 | 说明 |
|---|---|---|
| `DEEPSEEK_API_KEY` | 空 | 大模型 Key，**必填**（不填则生成类接口返回“AI 服务繁忙，请稍后再试”） |
| `LLM_BASE_URL` | `https://api.deepseek.com` | OpenAI 兼容地址，换模型只改这里 |
| `LLM_MODEL` | `deepseek-chat` | 模型名（P1 的 `model` 字段回显它） |
| `LLM_TIMEOUT` / `LLM_MAX_RETRIES` | 60 / 1 | 单次超时（秒）、失败重试次数 |
| `LLM_GEN_TIMEOUT` / `LLM_KP_TIMEOUT` | 75 / 25 | 长文本生成 / 知识点抽取的超时（秒） |
| `AI_HOST` / `AI_PORT` | 0.0.0.0 / 8000 | 监听地址与端口 |
| `STORE_DIR` | `./data/store` | 向量库目录（相对项目根） |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | 700 / 120 | 切块长度与重叠字符数 |
| `DEFAULT_TOP_K` / `MAX_TOP_K` | 4 / 10 | P3 默认 / 上限检索片段数 |

`.env` 已加入 `.gitignore`，**不要提交**；模板见 `.env.example`。

## 3. 接口清单（P1~P9）

所有接口 **HTTP 状态码恒为 200**，业务结果看 `code`（1 成功 / 0 失败），失败时 `msg` 是可直接展示给用户的中文。

| 编号 | 方法 & 路径 | 说明 | 主要实现 |
|---|---|---|---|
| P1 | `GET /health` | 探活，返回 `{status, model, vectorDb, llmConfigured}` | `routers/health.py` |
| P2 | `POST /ai/chat` | 多轮问答（历史由 Java 传入），返回 `{answer, knowledgePoints}` | `services.chat` |
| P3 | `POST /ai/qa-docs` | RAG 检索问答，返回 `{answer, sources[], knowledgePoints}` | `services.qa_docs` |
| P4 | `POST /doc/parse?docId=&userId=` | 同步解析入库（file 走 multipart），返回 `{docId,title,summary,knowledgePoints,chunkCount}` | `services.parse_document` |
| P5 | `POST /doc/delete` | 删除向量，**幂等**，`data=null` | `services.delete_document` |
| P6 | `POST /generate/exercise` | 出题，返回 `{exercises:[{no,type,question,options,answer,explanation}]}` | `services.exercise` |
| P7 | `POST /generate/summary` | 总结，返回 `{summary, keyPoints}` | `services.summary` |
| P8 | `POST /generate/advice` | 学习建议，返回 `{advice, plan:[{step,title,detail,estimatedDays}]}` | `services.advice` |
| P9 | `POST /analytics/extract-kp` | 批量抽知识点，返回 `{knowledgePoints}` | `services.extract_kp` |

### 错误文案（与契约 2.7 节一致，Java 原样透传前端）

| 场景 | msg |
|---|---|
| 参数缺失/格式非法/越界（含 FastAPI 默认 422，已统一转换） | `参数不合法` |
| P3 的 docId 在向量库中不存在 | `文档不存在` |
| P4 格式不支持 / 解析异常 | `文档解析失败，请更换文件后重试` |
| P4 扫描版 PDF 无有效文本 | `扫描版 PDF 无有效文本，建议使用文字版` |
| P2/P3/P9 模型调用失败或超时 | `AI 服务繁忙，请稍后再试` |
| P6/P7/P8 模型返回内容不可用 | `内容生成失败，请重试` |
| 未捕获异常 | `未知错误` |

> 慢接口耗时实测：P4 DOCX（3 页）≈4s，P3 ≈2s，P2 ≈3~6s，P6/P7/P8 ≈1~5s，远小于 Java 的 120s 读超时。

## 4. 文档解析与向量库

- **支持格式**：`.pdf`（pypdf 逐页抽文本，保留页码）、`.docx`（python-docx，段落 + 表格，`page=null`）、`.doc`（用本机 LibreOffice 转 docx 再解析，找不到 soffice 时按契约返回标准失败文案）；
- **切块**：按段落聚合到 ~700 字，块间重叠 120 字，超长段落按句末标点二次切分；
- **向量库**：Python 自管、**以 docId 为键**，一个 docId 一个 JSON 文件（`data/store/{docId}.json`），重启不丢；
- **检索**：`BM25 + 哈希 TF-IDF 余弦` 混合打分（纯本地、无外部服务），必要时叠加原文命中加权；
  之所以不用 Chroma/FAISS：本机没有可用的 embedding 服务，而这套混合检索对中文课程资料召回稳定且零依赖，接口对上层完全透明（P1 的 `vectorDb` 字段回显 `local-tfidf-bm25`）。

## 5. 自测

```bat
:: 进程内全量自测（32 项：正常链路 + 参数校验 + 错误文案 + 幂等）
.venv\Scripts\python.exe tests\selftest.py

:: 不打模型的结构/参数用例（快）
.venv\Scripts\python.exe tests\selftest.py --skip-llm

:: 打真实 HTTP 服务（uvicorn + multipart + 编码 + 耗时）
.venv\Scripts\python.exe run.py          :: 另开一个窗口
.venv\Scripts\python.exe tests\smoke_http.py

:: RAG 增强链路的离线自测（不调用大模型）
.venv\Scripts\python.exe tests\rag_unit_test.py
```

最近一次结果：`tests/selftest.py` **32 项全部通过（22.9s）**，`tests/smoke_http.py` 全部通过。

## 6. 目录结构

```
studymate-ai/
├─ app/
│  ├─ main.py          # FastAPI 入口：统一信封、异常处理（422→参数不合法）、请求日志
│  ├─ config.py        # .env 配置（模型/超时/向量库/切块）
│  ├─ result.py        # 信封 ok()/fail() + 契约标准文案常量 + BizError
│  ├─ schemas.py       # Pydantic 模型（CamelModel：内部 snake_case，对外小驼峰）
│  ├─ llm.py           # 模型调用层（OpenAI 兼容 + 超时/重试 + JSON 解析）
│  ├─ prompts.py       # 所有 Prompt 模板（Java 侧不拼 Prompt）
│  ├─ parsing.py       # PDF/DOC/DOCX 解析
│  ├─ textutils.py     # 清洗、切块、分词、片段截取
│  ├─ vectorstore.py   # 以 docId 为键的切片库 + 混合检索
│  ├─ knowledge.py     # 知识点抽取（含关键词兜底）、文档画像（摘要+知识点）
│  ├─ services.py      # P1~P9 业务实现
│  └─ routers/         # 路由：health / chat / doc / generate / analytics
├─ tests/selftest.py   # P1~P9 自测（进程内或 --base-url 打真实服务）
├─ tests/smoke_http.py # 真实 HTTP 冒烟（multipart、编码、耗时）
├─ run.py / start.bat  # 启动入口
├─ requirements.txt / .env / .env.example
└─ data/store/         # 向量库数据（首次运行自动创建）
```

## 7. 与 Java 联调注意事项

1. Java 侧 `python.base-url` 默认 `http://localhost:8000`，本服务端口一致，**Java 无需改动**；
2. 所有响应 `Content-Type: application/json; charset=utf-8`，中文不会乱码；
3. 业务失败一律 `HTTP 200 + code=0`，**不要用 4xx/5xx 表达业务错误**（Feign 会当成服务异常，错误文案就丢了）；
4. P4 是同步阻塞接口（模型摘要也在其中完成），Java 已用线程池限流 2~3 并发；
5. **P6 的 `data` 结构**：契约规定 `{"exercises":[...]}`，本服务按契约输出；`AiClient.genExercise` 原先按“裸数组”反序列化，属于代码与契约不一致，已在 Java 侧修正为 `AiResult<ExerciseData>`，并让 `ExerciseData` 同时兼容两种形态（旧的 `mock-python-server.js` 仍然可用）。

## 8. RAG 毕业设计增强（2026-12）

在 P1~P11 之上新增了可解释的 RAG 链路与实验接口，详细说明见项目根目录
`RAG改造说明.md`：

- `POST /rag/debug`：BM25 / 向量 / 精确匹配三路召回、RRF、可选重排、参数调节；
- `POST /rag/chunks/preview`：结构感知 / 段落 / 固定窗口分块预览对比；
- `POST /rag/reindex`、`POST /rag/meta`：索引重建与资料元数据同步；
- `POST /rag/evaluate`：Recall@k、MRR、nDCG、引用准确率、句子支持率、拒答准确率、消融实验；
- `POST /rag/tools/evaluate`：出题 / 总结 / 建议的结构合规抽检；
- `GET /rag/logs`：最近 RAG 请求的内存日志。

`POST /ai/qa-docs` 的旧字段保持兼容，新增 `confidence`、`refused`、`queryAnalysis`、
`citationCoverage` 以及带完整原文、标题路径、版本、可信度分级的 `sources`。
`POST /generate/exercise`、`POST /generate/summary` 支持可选 `docIds`，用于基于课程资料检索片段后生成。

> 说明：向量通道采用本地哈希 TF-IDF 余弦作为稠密向量近似（零外部依赖）；重排为本地词面重排。
> 若后续接入 BGE-M3 / BGE-Reranker，只需替换 `app/vectorstore.py` 中对应评分函数，接口与前端无需改变。
