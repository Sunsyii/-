"""智学伴 Python AI 服务启动入口。

用法：
    .venv\\Scripts\\python.exe run.py            # 工作区自带虚拟环境
    python run.py                                # 或直接用系统 Python
默认监听 0.0.0.0:8000（Java 的 python.base-url 就指向 http://localhost:8000）。
"""
from __future__ import annotations

import uvicorn

from app.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        log_level="info",
        access_log=False,  # 访问日志已由 app.main 的中间件按统一格式打印
    )
