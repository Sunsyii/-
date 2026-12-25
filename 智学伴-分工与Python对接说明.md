# 智学伴（StudyMate）项目分工与 Python 对接说明

> **收件人**：负责 Python（FastAPI + 模型调用）部分的同学
> **发件人**：负责 Java（Spring Boot）部分的同学
> **配套契约**：《智能学习助手-接口文档.md》**v2.2** —— 这是三方唯一接口契约，本文只是交接摘要，字段细节以契约为准；任何改动先改契约再改代码。

---

## 1. 项目架构与三方分工

```
Vue3 前端  ──HTTP──▶  Spring Boot (Java, :8080)  ──OpenFeign──▶  FastAPI (Python, :8000)  ──▶  大模型 API
   用户/页面            业务逻辑 + 全部数据库                        解析 / 向量 / 模型调用
```

| 角色 | 技术栈 | 端口 | 职责 |
|---|---|---|---|
| 前端 | Vue3 | 5173 | 页面与交互，只和 Java 通信 |
| **Java（已完成）** | Spring Boot 3.5.15 + MyBatis + MySQL | 8080 | 用户/会话/文档/生成/统计的 26 个接口，全部业务数据落 MySQL，通过 Feign 调 Python |
| **Python（待你完成）** | FastAPI | 8000 | P1~P9 共 9 个接口：文档解析、向量化存储、所有大模型调用（问答/RAG/出题/总结/建议/知识点抽取） |

**数据归属（互不碰对方的存储）**：

- MySQL（`studymate` 库，8 张表）全部归 Java，你**不需要也不应该**连 MySQL。
- 你自己管理向量库/切片缓存（FAISS、Chroma、sqlite 都行，怎么简单怎么来），以 `docId` 为键。
- 大模型的 API Key、`.env` 等全部在 Python 侧管理，Java 完全不接触。

---

## 2. Java 侧已经完成的事情（你可以直接依赖）

1. **26 个对前端的接口全部实现并跑通**：A1~A5（用户注册/登录/资料/改密）、B1~B5（问答）、C1~C5（文档上传/轮询/问答/删除）、D1~D6（出题/总结/建议/记录/反馈）、E1~E5（学习统计）。
2. **调用你的 Feign 客户端已写好**：`StudyMate/src/main/java/com/just/studymate/client/AiClient.java` —— 这个文件就是 Java 调你的**全部方法签名**，是最准确的参考。
3. **登录态**：JWT（header 名 `token`，7 天），前端所有请求带 token，Java 负责鉴权，**你收到的请求不带任何鉴权信息**（仅限内网可达）。
4. **文档状态机**：C1 上传后立即返回 `PARSING`，Java 用独立线程池（2~3 线程）异步调你的 P4，按你的返回置 `READY`/`FAILED`；前端每 2 秒轮询。
5. **数据库**：`StudyMate/schema/studymate.sql` 一键建库建表，开箱即跑。
6. **全链路联调已验证**：我写了一个假 Python 服务（`mock-python-server.js`）把 B/C/D 全流程跑通过，所以你按契约实现后，Java 侧**零改动**直连即可。
7. 契约文档升到 v2.2，改了两处（和你直接相关）：① Spring Cloud BOM 用 2025.0.0；② **P4 的 docId/userId 走 query 参数**（见下文 P4）。

---

## 3. Java 是怎么调你的（重要，决定你的返回值怎么写）

| 约定 | 说明 |
|---|---|
| 地址 | Feign 直连 `${python.base-url}`，Java 配置里当前是 `http://localhost:8000`，无注册中心、无鉴权头 |
| 统一信封 | 所有接口返回 `{ "code": 1, "msg": "成功", "data": ... }`，**HTTP 状态码恒为 200** |
| **业务失败** | `code=0` + 你自己的 msg（HTTP 仍是 200）。Java 会把你的 **msg 原样透传给前端**，所以 msg 要写成能直接展示的话（如"文档不存在"） |
| **千万不要** | 用 HTTP 404/500 表达业务错误——Java 的 Feign 把任何非 200 都当"服务异常"，前端只会看到"AI 服务繁忙，请稍后再试"，你的错误信息就丢了 |
| 连不上/超时 | Java 捕获后统一返回"AI 服务繁忙，请稍后再试" |
| 超时时间 | 连接 3 秒；**读取 120 秒**（P2/P3/P4/P6/P7/P8 都是慢接口，放心慢慢生成） |
| JSON 字段 | **一律小驼峰**（`docId`、`knowledgePoints`），时间不需要你返回 |
| 慢接口并发 | 不要求；Java 侧文档解析已用线程池限流到 2~3 并发 |

---

## 4. 你要完成的 9 个接口（P1~P9）

### 总览

| 编号 | 接口 | 方法 & 路径 | 用途 | 优先级 |
|---|---|---|---|---|
| P1 | 健康检查 | GET `/health` | Java/运维探活 | ★ 第一周 |
| P2 | 智能问答 | POST `/ai/chat` | 普通对话（无文档） | ★ 第一周 |
| P3 | 资料问答 | POST `/ai/qa-docs` | RAG 检索问答，带来源 | ★ |
| P4 | 文档解析入库 | POST `/doc/parse` | 解析/切块/向量化，**同步阻塞** | ★ |
| P5 | 删除文档向量 | POST `/doc/delete` | 幂等删除 | ★ |
| P6 | 生成练习题 | POST `/generate/exercise` | 按知识点出题 | 第二周 |
| P7 | 生成总结 | POST `/generate/summary` | 知识点总结笔记 | 第二周 |
| P8 | 生成建议 | POST `/generate/advice` | 薄弱点学习计划 | 第二周 |
| P9 | 知识点批量抽取 | POST `/analytics/extract-kp` | 低频兜底（批量补抽） | 最后做 |

---

### P1 健康检查

- `GET /health` → `{ "code": 1, "msg": "成功", "data": { "status": "UP" } }`

### P2 智能问答

- 请求（JSON Body）：

```json
{ "userId": 1, "sessionId": 101, "messages": [ { "role": "user", "content": "什么是 TCP？" }, { "role": "assistant", "content": "TCP 是……" }, { "role": "user", "content": "那三次握手呢？" } ] }
```

- `messages` 按时间**升序**、最多 20 条，**最后一条必为当前用户提问**；`userId`/`sessionId` 用于你的日志与限流。
- 返回 data：`{ "answer": "……(markdown)", "knowledgePoints": ["TCP", "三次握手"] }`
- 知识点从**最后一条用户提问**里抽，0~5 个，可为空数组，每个 ≤50 字（Java 落库供 E3 统计）。

### P3 资料问答（RAG）

- 请求：`{ "userId": 1, "docIds": [9, 12], "question": "滑动窗口是什么？", "topK": 4 }`（topK 可不传，默认 4；docIds 1~5 个，都已由 P4 入库）
- 返回 data：

```json
{ "answer": "……[1][2]", "sources": [ { "docId": 9, "docName": "计算机网络-第3章.pdf", "page": 45, "snippet": "原文片段≤200字" } ], "knowledgePoints": ["滑动窗口"] }
```

- `sources` 顺序与正文 `[1][2]` 标注对应；Word 文档 `page` 可为 null。
- 向量库里没有对应 docId 时返回 `code=0, msg="文档不存在"`（HTTP 200）。

### P4 文档解析入库（细节最多，注意参数位置）

- **`POST /doc/parse`**，`multipart/form-data` + query 参数：
  - `file`：原始文件（pdf/doc/docx，≤20MB），走 **multipart body**；
  - `docId`、`userId`：走 **query 参数**（Java 的 Feign `@RequestParam` 就是发在 query 上，FastAPI 写法：`docId: int = Query(...), userId: int = Query(...)`）。
- **同步阻塞**：解析完才返回（模型摘要也要在这做完），Java 在线程池里等 120 秒。
- 返回 data：`{ "docId": 9, "title": "……", "summary": "≤300字摘要", "knowledgePoints": ["……"], "chunkCount": 42 }`
- 任何失败（格式不支持/扫描件无文本/向量化异常）返回 `code=0` + 明确 msg（如"文档解析失败，请更换文件后重试"），Java 会置 FAILED 并把这个 msg 存给前端看。

### P5 删除文档向量

- 请求：`{ "docId": 9, "userId": 1 }`；返回 data 为 `null`。
- **幂等**：docId 不存在也返回成功（code=1）；只有缺参数才算 `code=0`。

### P6 生成练习题

- 请求：`{ "knowledgePoint": "TCP 三次握手", "count": 3, "difficulty": "medium", "questionType": "mixed" }`（count 1~10；difficulty `easy/medium/hard`；questionType `choice/short_answer/mixed`）
- 返回 data：

```json
{ "exercises": [ { "no": 1, "type": "choice", "question": "……", "options": ["一次", "两次", "三次", "四次"], "answer": "三次", "explanation": "……" } ] }
```

- `type`：`choice`（选择题，带 options）或 `short_answer`（简答，options 可为 null）；`no` 从 1 连续编号；answer/explanation 是给前端核对用的，照常返回。

### P7 生成知识点总结

- 请求：`{ "knowledgePoint": "TCP 三次握手" }`
- 返回 data：`{ "summary": "……(markdown)", "keyPoints": ["SYN", "SYN+ACK", "ACK"] }`

### P8 生成学习建议

- 请求：`{ "weakPoints": ["滑动窗口", "子网划分"] }`（1~10 个）
- 返回 data：

```json
{ "advice": "……", "plan": [ { "step": 1, "title": "阶段标题", "detail": "具体安排", "estimatedDays": 3 } ] }
```

### P9 知识点批量抽取（低频兜底）

- 请求：`{ "texts": ["问题1", "问题2"] }`（≤100 条，单条 ≤2000 字）
- 返回 data：`{ "knowledgePoints": ["TCP", "子网划分"] }`（合并去重，≤50 个）
- 说明：日常链路里知识点来自 P2/P3 的返回（Java 已落库），P9 用于历史数据补抽，**Java 目前未接入**，你按契约实现即可，最后做。

---

## 5. 联调方式（强烈建议先跑 mock 看真实请求）

1. **看 Java 发给你的真实请求长什么样**：项目根目录有一个假 Python 服务 `mock-python-server.js`（node 写的，覆盖 P1~P9 全部路由，控制台会打印每个请求）：

   ```
   node D:\DeepseekHarness\workspace\企业实践\mock-python-server.js
   ```

   它在 8000 端口。Java 启动后随便发个提问，你就能在 mock 控制台看到 Java 实际发来的 method/url/body。

2. **Java 怎么跑**（如果你要本地联调）：

   ```
   cd D:\DeepseekHarness\workspace\企业实践\StudyMate
   mvn package -DskipTests
   java -jar target\StudyMate-0.0.1-SNAPSHOT.jar
   ```

   需要本机 MySQL，先执行 `schema/studymate.sql` 建库；测试账号直接调 A1 注册接口造即可。

3. **切换到你的真服务**：关掉 mock，你的 uvicorn 起在 8000 端口即可，Java 零改动。如果端口不同，改 Java 的 `application.yml` 里 `python.base-url` 一行。

4. **建议开发顺序**：P1 → P2（先接模型，前端就能演示整条问答链路）→ P4/P5（文档链路）→ P3（RAG）→ P6/P7/P8 → P9。每交付一个，Java 侧对应接口即自动生效，无需通知我改代码。

---

## 6. 自测清单（每个都用 HTTP 200 + 信封格式）

- [ ] P1 返回 `{"code":1,...}`，Java 启动日志不再报 Feign 连接失败
- [ ] P2：传 3 条 messages，能返回 answer + 0~5 个知识点；空 messages 返回 `code=0 msg="参数不合法"`
- [ ] P3：docIds 有向量 → answer 带 [1][2] 和 sources；docId 没入过库 → `code=0 msg="文档不存在"`（注意不是 404）
- [ ] P4：用 curl 发 multipart + query 参数（见下），正常返回 5 个字段；故意传 .txt 文件 → `code=0 msg="文档解析失败，请更换文件后重试"`
- [ ] P5：删除两次都返回成功（幂等）
- [ ] P6/P7/P8：字段名与上文完全一致（小驼峰），慢生成也不超过 120 秒
- [ ] 所有业务错误都是 HTTP 200 + code=0，没有任何接口用 4xx/5xx 表达业务失败

P4 自测 curl 示例（Java 实际就是这种形态）：

```
curl -X POST "http://localhost:8000/doc/parse?docId=1&userId=1" -F "file=@test.pdf"
```

---

有任何字段对不上、想加参数、或者发现 Java 侧调用行为和你预期不一致的地方，先在群里说，我们改契约文档再动代码。
