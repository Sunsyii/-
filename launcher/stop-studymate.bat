@echo off
rem ==================================================================
rem  StudyMate stopper - stops the three background services.
rem ==================================================================
chcp 65001 >nul
title StudyMate Stopper

set "PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if not exist "%PS%" set "PS=powershell.exe"

"%PS%" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0stop-studymate.ps1"
echo.
pause
exit /b 0
