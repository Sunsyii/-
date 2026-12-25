# 智学伴 StudyMate · GitHub 安全上传说明

## 已生成的脱敏模板

项目中已经放好以下可提交文件：

- `StudyMate/src/main/resources/application.example.yml`
  - 数据库密码：`${DB_PASSWORD:change_me}`
  - JWT 签名密钥：`${JWT_SECRET:change_me_to_a_long_random_secret}`
- `studymate-ai/.env.example`
  - 大模型 API Key：`your_deepseek_api_key_here`
- 项目根目录 `.gitignore`
  - 已忽略真实的 `application.yml`、`studymate-ai/.env`、运行日志、上传资料、`target/`、`node_modules/` 等。

本目录中的副本与项目内模板内容一致，便于单独保存/打包。

## 必须排除的真实文件

以下文件包含真实凭据，**绝对不要上传**：

- `StudyMate/src/main/resources/application.yml`（真实数据库密码 + JWT 密钥）
- `studymate-ai/.env`（真实 API Key）
- `.runtime/`、`StudyMate/.tmp/`、`*.log`
- `StudyMate/uploads/`、`studymate-ai/data/`
- `StudyMate/target/`、`studymate-web/node_modules/`、`studymate-web/dist/`

根目录 `.gitignore` 已覆盖这些路径。请使用 Git 命令提交，不要用 GitHub 网页拖拽上传整个项目目录（网页上传不会读取 `.gitignore`）。

## 推荐上传步骤

在 `D:\桌面\企业实践` 打开 PowerShell：

```powershell
git init
git add .
git status --short
```

先确认 `git status` 的输出中**没有**：

```text
StudyMate/src/main/resources/application.yml
studymate-ai/.env
.runtime/
StudyMate/target/
studymate-web/node_modules/
studymate-web/dist/
```

确认后再提交和推送：

```powershell
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/你的用户名/你的仓库名.git
git push -u origin main
```

如果仓库已经初始化过，改用 `git add -A`，并同样先检查 `git status`。

## 本地运行前恢复真实配置

克隆到新电脑后：

```powershell
copy StudyMate\src\main\resources\application.example.yml StudyMate\src\main\resources\application.yml
copy studymate-ai\.env.example studymate-ai\.env
```

然后：

1. 在 `StudyMate/src/main/resources/application.yml` 中把 `${DB_PASSWORD:change_me}` 改为自己的 MySQL 密码，把 JWT 密钥改为至少 32 位随机字符串（也可以设置同名环境变量 `DB_PASSWORD`、`JWT_SECRET`）。
2. 在 `studymate-ai/.env` 中填写自己的 `DEEPSEEK_API_KEY`（或兼容服务的 API Key、地址、模型名）。
3. 不要把填写后的 `application.yml`、`.env` 再次提交。

## 额外安全检查

- 旧的数据库密码曾经出现在本地说明文档中，现已脱敏；建议为本机 MySQL 更换一个强密码。
- 如果真实 API Key 曾经被发送到聊天、截图、网盘或公开仓库，请到模型服务控制台吊销并重新生成 Key。
- 数据库中的模型设置 Key 使用 JWT 密钥派生加密；更换 JWT 密钥后，需要到「模型设置」重新保存每个用户的 API Key。
- 演示账号口令不要直接写进公开 README；项目内的演示口令提示已替换为占位符。
