@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    set "PY=.venv\Scripts\python.exe"
) else (
    set "PY=python"
)
echo [StudyMate AI] 使用解释器：%PY%
echo [StudyMate AI] 启动后监听 http://localhost:8000 （Java 的 python.base-url 指向它）
%PY% run.py
pause
