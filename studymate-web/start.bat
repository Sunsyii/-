@echo off
chcp 65001 >nul
cd /d %~dp0
title 智学伴 StudyMate 前端

if not exist node_modules (
  echo [1/2] 首次运行，正在安装前端依赖（约 1~2 分钟）...
  call npm install
  if errorlevel 1 (
    echo.
    echo 依赖安装失败，尝试使用国内镜像重试...
    call npm install --registry=https://registry.npmmirror.com
  )
)

echo [2/2] 启动前端开发服务器：http://localhost:5173
echo       （请确认 Java 后端已在 8080 端口运行）
echo.
call npm run dev
