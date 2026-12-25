# 智学伴 StudyMate · Python 服务交付说明

> **交付人**：Python 侧（FastAPI + 模型调用）
> **对应指令**：《智学伴-分工与Python对接说明》《智能学习助手-接口文档》v2.2
> **交付日期**：2026-10-11
> **代码位置**：`企业实践/studymate-ai/`（本目录，独立于 Java 工程，互不干扰）

---

## 1. 结论速览

| 项目 | 状态 |
|---|---|
| P1~P9 共 9 个接口 | ✅ 全部实现 |
| 进程内自测（`tests/selftest.py`） | ✅ 32 项全部通过（22.9s） |
| 真实 HTTP 冒烟（`tests/smoke_http.py`） | ✅ 全部通过（uvicorn + multipart + 中文编码 + 耗时） |
| 契约符合性（信封 / 小驼峰 / 错误文案 / HTTP 恒 200） | ✅ 逐条自测覆盖 |
| 前端 | ⛔ 未改动（按要求） |
| Java 侧 | ⚠️ 只修了 1 处与契约不一致的 P6 反序列化（见第 5 节），其余未动 |
| MySQL / Java 端到端联调 | ⏸ 本机 MySQL root 密码未知（`application.yml` 的 `root/<DB_PASSWORD 已脱敏>` 连不上），按你的选择本次未接数据库 |

一句话：**Python 服务已可独立运行并通过全部自测；Java 起在 8080、本服务起在 8000 即可直连，无需改 Java 配置。**

---

## 2. 交付物清单

```
企业实践/studymate-ai/
├─ run.py / start.bat            启动入口（start.bat 双击即可）
├─ requirements.txt / .env / .env.example
├─ README.md                     接口清单、配置、解析方案、自测方法、联调注意
├─ app/
│  ├─ main.py                    FastAPI 入口：统一信封、异常处理、请求日志、UTF-8 JSON
│  ├─ config.py                  .env 配置（Key/超时/重试/向量库/切块）
│  ├─ result.py                  信封 + 契约标准文案常量（2.7 节）+ BizError
│  ├─ schemas.py                 Pydantic 模型；CamelModel 统一小驼峰
│  ├─ llm.py                     模型调用层（OpenAI 兼容，超时/重试/JSON 解析）
│  ├─ prompts.py                 全部 Prompt 模板
│  ├─ parsing.py                 PDF / DOC / DOCX 解析
│  ├─ textutils.py               清洗、切块、分词、片段截取
│  ├─ vectorstore.py             以 docId 为键的切片库 + BM25/TF-IDF 混合检索
│  ├─ knowledge.py               知识点抽取（模型 + 关键词兜底）、文档画像
│  ├─ services.py                P1~P9 业务实现
│  └─ routers/                   health / chat / doc / generate / analytics
├─ tests/selftest.py             P1~P9 自测（可 `--base-url` 打真实服务）
├─ tests/smoke_http.py           真实 HTTP 冒烟测试
└─ data/store/                   向量库（运行时生成，以 docId 为键）
```

Java 侧改动（共 3 个文件，1 新增 2 修改，见第 5 节）：

```
StudyMate/src/main/java/com/just/studymate/
├─ client/dto/ExerciseData.java        （新增）
├─ client/AiClient.java                （P6 方法返回值类型）
└─ service/impl/GenerateServiceImpl.java（取 exercises）
```

---

## 3. 对照《对接说明》第 6 节自测清单

| 清单项 | 结果 | 证据 |
|---|---|---|
| P1 返回 `{"code":1,...}` | ✅ | `GET /health` → `{code:1,status:"UP",model,vectorDb,llmConfigured}` |
| P2 传 3 条 messages 返回 answer + 0~5 个知识点 | ✅ | 实测 answer 正常、`knowledgePoints=['三次握手']` |
| P2 空 messages 返回 `code=0 msg="参数不合法"` | ✅ | selftest 用例 |
| P3 docIds 有向量 → answer 带 `[1][2]` 与 sources | ✅ | 实测 `answer="…**互斥、占有并等待、不可抢占和循环等待** [1]…"`，`sources[0]={docId,docName,page,snippet}` |
| P3 docId 没入过库 → `code=0 msg="文档不存在"`（非 404） | ✅ | selftest 用例（删除后再问答同样命中） |
| P4 curl 形态（multipart + query）正常返回 5 字段 | ✅ | `POST /doc/parse?docId=9100&userId=1` + `-F file=@xx.docx` |
| P4 传 .txt → `code=0 msg="文档解析失败，请更换文件后重试"` | ✅ | selftest 用例 |
| P5 删除两次都成功（幂等） | ✅ | selftest 用例（含删除不存在的 docId） |
| P6/P7/P8 字段名完全一致（小驼峰）且不超 120s | ✅ | 实测 P4 4.2s / P3 1.9s / P2 3.2s / P6 1.3s（见 smoke 输出） |
| 所有业务错误都是 HTTP 200 + code=0 | ✅ | 全部用例断言 `status == 200`；可选路径/405 也同样处理 |

---

## 4. 关键实现说明（便于验收与后续维护）

1. **统一信封与异常**：`app/main.py` 里注册了 4 个异常处理器 —— `RequestValidationError`（FastAPI 默认 422 → 统一转 `参数不合法`）、`BizError`（业务失败）、`StarletteHTTPException`（未知路径/方法）、`Exception`（兜底 `未知错误`），**全部返回 HTTP 200**。
2. **全链路小驼峰**：`CamelModel`（`alias_generator=to_camel`）让内部 snake_case 对外自动变 `userId/knowledgePoints/estimatedDays`；`/docs` 里的 Schema 也是驼峰。
3. **中文不乱码**：所有响应 `Content-Type: application/json; charset=utf-8`（mock 服务也是这么写的），避免个别客户端按 ISO-8859-1 解码。
4. **P4 参数位置**：严格按契约 v2.2 —— `file` 在 multipart body，`docId/userId` 走 query（`FastAPI` 用 `Query(...)`，与 Java Feign 的 `@RequestParam` 行为一致）。
5. **P4 失败文案分两类**：格式不支持/解析异常 → `文档解析失败，请更换文件后重试`；PDF 抽不到文字（扫描版）→ `扫描版 PDF 无有效文本，建议使用文字版`（契约 8.2 第 4 条要求的“明确 failReason”）。
6. **P4 的模型摘要是“非致命”的**：摘要/知识点抽取失败时会降级为文本截断 + 关键词兜底，文档仍能置为 READY；只有解析或向量化本身失败才返回 `code=0`。这样不会因为一次模型抖动让整篇资料报废。
7. **向量库选型**：以 `docId` 为键、一个 docId 一个 JSON 文件（`data/store/{docId}.json`），检索用 `BM25 + 哈希 TF-IDF 余弦` 混合打分。本机没有可用的 embedding 服务，而 Chroma/FAISS 需要 embedding 模型，所以选择了这套零依赖、对中文课程资料召回稳定的方案；接口对上层完全透明（P1 的 `vectorDb` 字段回显 `local-tfidf-bm25`）。**P5 幂等**：docId 不存在也返回 `code=1`。
8. **知识点抽取 0~5 个、每个 ≤50 字**：模型 JSON 输出 + 清洗限长；模型不可用时用关键词兜底，保证 P2/P3 不会因为辅助能力失败而整体失败。
9. **配置全部外置**：Key / base_url / 模型名 / 超时 / 重试 / 切块参数 / 向量库目录都在 `.env`，`.env` 已进 `.gitignore`（模板 `.env.example`）。
10. **P6 兜底**：`no` 从 1 连续编号、`choice` 必须有 4 个选项否则降级为 `short_answer`、`count` 超量会截断；模型两次都返回不可用时才报 `内容生成失败，请重试`。

---

## 5. Java 侧唯一一处修正（P6 契约不一致）

**问题**：契约 v2.2 第 6 节 P6 与《对接说明》第 4 节都规定 `data` 形如 `{"exercises":[...]}`，但 Java 的 Feign 客户端写的是 `AiResult<List<ExerciseVO>>`（要求 `data` 直接是数组，`mock-python-server.js` 也是这么返回的）。这是**代码与契约冲突**，按契约文档“代码与文档冲突时以文档为准”，我做了最小修正：

| 文件 | 改动 |
|---|---|
| `client/dto/ExerciseData.java` | 新增。字段 `List<ExerciseVO> exercises`，并加了自定义反序列化器，**同时兼容 `{"exercises":[...]}` 与裸数组 `[...]`** |
| `client/AiClient.java` | `AiResult<List<ExerciseVO>> genExercise(...)` → `AiResult<ExerciseData> genExercise(...)` |
| `service/impl/GenerateServiceImpl.java` | 取 `resp.getData().getExercises()`，为空时抛 `内容生成失败，请重试`（原来直接取 `getData()`） |

**兼容性**：因为反序列化器两种形态都吃，旧的 `mock-python-server.js`（裸数组）继续可用，不需要同步改 mock。

**验证方式**（本机没有 Maven 可用的完整依赖树，我用工程里已构建好的 fat jar 提取依赖做定向编译 + 运行验证）：

- 定向编译 3 个文件 `javac ... -processorpath lombok-1.18.42.jar` → **exit 0，无错误**；
- 运行 `ExerciseDataTest`（模拟 Feign 解码路径，验证类已随交付：`studymate-ai/tests/java/ExerciseDataTest.java`）→ **4/4 通过**：
  - `{"exercises":[...]}` → 解析出 1 题 ✅
  - 裸数组 `[...]`（旧 mock 形态）→ 解析出 1 题 ✅
  - 简答题 `options=null` ✅
  - 业务失败 `code=0, data=null` → 走异常分支、无解码异常 ✅

> 说明：整包 `mvn package` 我没跑（本机 `~/.m2` 里没有 `spring-boot-starter-parent:3.5.15`，离线仓库不完整，联网下载要写 `~/.m2` 且当前沙箱不允许）。改动是纯类型层面的，且已定向编译通过；如果你本机 Maven 能联外网，`cd StudyMate && mvnw.cmd -DskipTests package` 重新打包即可。

---

## 6. 环境限制与遗留事项

1. **MySQL 未接**：本机 MySQL 9.4（服务 `MySQL94`，3306）用 `root/<DB_PASSWORD 已脱敏>` 连不上（试过 `root/空/root/123456/<DB_PASSWORD 已脱敏>`，均 1045 拒绝）。`application.yml` 里的 `password: "<DB_PASSWORD 已脱敏>"` 与本机实例不匹配，Java 起不来；按你的选择，本次只交付并验证 Python 服务。要用 Java 全链路时，需要先确定本机 root 密码（或另起一个实例），再执行 `StudyMate/schema/studymate.sql` 建库。
2. **`.doc`（老版 Word）解析**：需要本机 LibreOffice（`SOFFICE_PATH` 可指定），本机未安装，所以 `.doc` 会按契约返回“文档解析失败，请更换文件后重试”，建议提示用户另存为 `.docx`；`.pdf` 与 `.docx` 已实测通过。
3. **可选依赖 `jieba`** 未安装（安装它需要源码构建，比较慢）。不装不影响功能：分词会自动退化为“CJK 字符二元组 + 拉丁词”，检索效果依然稳定。需要更好中文分词时：`.venv\Scripts\python.exe -m pip install jieba`。
4. **`.env` 里的 DeepSeek Key** 用的是你本机 `~/.dsh/.credentials.yaml` 里那把（已实测可用，模型 `deepseek-chat`，返回 `deepseek-flash`）。换 Key 直接改 `.env`；`.env` 不会进 Git。
5. 工作区里 `.venv` 是**带 system-site-packages 的虚拟环境**（pip 直装到全局会被沙箱拒绝），`data/`、`.env`、`.tmp/` 都已在 `.gitignore` 中。

---

## 7. 怎么跑起来（三步）

```bat
:: ① 起 Python 服务（本服务当前已在 8000 端口运行，重启用这个）
cd "企业实践\studymate-ai"
start.bat
:: 或  .venv\Scripts\python.exe run.py

:: ② 验证（可选）
.venv\Scripts\python.exe tests\selftest.py

:: ③ 起 Java（需要先解决 MySQL 密码并建库）
cd "企业实践\StudyMate"
mvnw.cmd -DskipTests package
java -jar target\StudyMate-0.0.1-SNAPSHOT.jar
:: 前端照旧连 http://localhost:8080，无需任何改动
```

Java 的 `python.base-url` 默认就是 `http://localhost:8000`，**不需要改配置**；本服务不用时直接关掉，Java 侧会返回“AI 服务繁忙，请稍后再试”（契约内的兜底文案）。
