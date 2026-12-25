@echo off
rem ==================================================================
rem  StudyMate launcher - thin wrapper around launch-studymate.ps1
rem  Double-click, or use the desktop shortcut.
rem ==================================================================
chcp 65001 >nul
title StudyMate Launcher
mode con: cols=96 lines=34 >nul 2>nul

set "PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if not exist "%PS%" set "PS=powershell.exe"

"%PS%" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0launch-studymate.ps1" %*
exit /b %errorlevel%
