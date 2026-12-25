<#
    智学伴 StudyMate · 一键启动器
    ------------------------------------------------------------------
    依次拉起 Python AI 服务(8000) → Java 后端(8080) → Vue 前端(5173)，
    三个都健康后再用默认浏览器打开页面，随后自动关闭本窗口（服务留在后台）。

    参数：
      -NoBrowser   只启动服务，不打开浏览器（自检用）
      -KeepOpen    结束后暂停，不自动关闭窗口（自检用）
#>
param(
    [switch]$NoBrowser,
    [switch]$KeepOpen
)

$ErrorActionPreference = 'Stop'

$Root    = Split-Path -Parent $PSScriptRoot
$WebDir  = Join-Path $Root 'studymate-web'
$AiDir   = Join-Path $Root 'studymate-ai'
$JavaDir = Join-Path $Root 'StudyMate'
$RunDir  = Join-Path $Root '.runtime'
$LogDir  = Join-Path $RunDir 'logs'
$PidFile = Join-Path $RunDir 'services.json'
$Url     = 'http://127.0.0.1:5173/'

# ---------------------------------------------------------------- 输出帮助函数
function Show-Banner {
    Write-Host ''
    Write-Host '  ============================================================' -ForegroundColor DarkCyan
    Write-Host '        智 学 伴   S t u d y M a t e   ——   一 键 启 动' -ForegroundColor Cyan
    Write-Host '  ============================================================' -ForegroundColor DarkCyan
    Write-Host ("   项目目录 : {0}" -f $Root) -ForegroundColor DarkGray
    Write-Host ("   运行日志 : {0}" -f $LogDir) -ForegroundColor DarkGray
    Write-Host ''
}

function Step([int]$n, [int]$total, [string]$text) {
    Write-Host ''
    Write-Host ("  [{0}/{1}] {2}" -f $n, $total, $text) -ForegroundColor Cyan
}
function Ok([string]$text)   { Write-Host ("         [OK] " + $text) -ForegroundColor Green }
function Info([string]$text) { Write-Host ("         " + $text)      -ForegroundColor Gray }
function Warn([string]$text) { Write-Host ("         [!] " + $text)  -ForegroundColor Yellow }

# ---------------------------------------------------------------- 基础探测
function Test-Port([int]$Port) {
    $client = $null
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $iar = $client.BeginConnect('127.0.0.1', $Port, $null, $null)
        if (-not $iar.AsyncWaitHandle.WaitOne(500, $false)) { return $false }
        $client.EndConnect($iar)
        return $true
    } catch {
        return $false
    } finally {
        if ($client) { $client.Close() }
    }
}

function Wait-Port([int]$Port, [int]$TimeoutSec) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        if (Test-Port $Port) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

function Wait-Http([string]$TargetUrl, [int]$TimeoutSec) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        try {
            $resp = Invoke-WebRequest -Uri $TargetUrl -UseBasicParsing -TimeoutSec 3
            if ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 500) { return $true }
        } catch { }
        Start-Sleep -Milliseconds 700
    }
    return $false
}

function Resolve-Java {
    $cands = New-Object System.Collections.Generic.List[string]
    if ($env:JAVA_HOME) { $cands.Add((Join-Path $env:JAVA_HOME 'bin\java.exe')) }
    $cmd = Get-Command java.exe -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source) { $cands.Add($cmd.Source) }
    foreach ($c in $cands) {
        if ($c -and (Test-Path -LiteralPath $c)) { return $c }
    }
    return $null
}

function Resolve-Exe([string]$Name) {
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source) { return $cmd.Source }
    return $null
}

# 探测某个 python 是否装齐 AI 服务需要的依赖
# （.venv 若从别的电脑拷贝过来，pyvenv.cfg 里的解释器路径会失效）
function Test-PythonDeps([string]$Exe) {
    try {
        $null = & $Exe -c "import fastapi, uvicorn, pypdf, docx, openai, dotenv, numpy" 2>&1
        if ($LASTEXITCODE -ne 0) { return $false }
        return $true
    } catch {
        return $false
    }
}

function Resolve-Python {
    $venv = Join-Path $AiDir '.venv\Scripts\python.exe'
    $cands = New-Object System.Collections.Generic.List[object]
    if (Test-Path -LiteralPath $venv) {
        $cands.Add([pscustomobject]@{ Exe = $venv; Label = '项目虚拟环境 .venv' })
    }
    $sys = Resolve-Exe 'python.exe'
    if ($sys -and ($sys -ne $venv)) {
        $cands.Add([pscustomobject]@{ Exe = $sys; Label = '系统 Python' })
    }
    $venvFailed = $false
    foreach ($c in $cands) {
        if (Test-PythonDeps $c.Exe) {
            return [pscustomobject]@{ Exe = $c.Exe; Label = $c.Label; VenvBroken = $venvFailed }
        }
        if ($c.Exe -eq $venv) { $venvFailed = $true }
    }
    return [pscustomobject]@{ Exe = $null; Label = $null; VenvBroken = $venvFailed }
}

# ---------------------------------------------------------------- 启动进程
function Start-App([string]$Name, [string]$Exe, [string[]]$Arguments, [string]$WorkDir) {
    $out = Join-Path $LogDir ($Name + '.log')
    $err = Join-Path $LogDir ($Name + '.err.log')
    if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Force -ErrorAction SilentlyContinue }
    if (Test-Path -LiteralPath $err) { Remove-Item -LiteralPath $err -Force -ErrorAction SilentlyContinue }
    $proc = Start-Process -FilePath $Exe -ArgumentList $Arguments -WorkingDirectory $WorkDir `
        -WindowStyle Hidden -RedirectStandardOutput $out -RedirectStandardError $err -PassThru
    return $proc
}

function Show-LogTail([string]$Name, [int]$Lines = 12) {
    foreach ($suffix in @('.err.log', '.log')) {
        $f = Join-Path $LogDir ($Name + $suffix)
        if (-not (Test-Path -LiteralPath $f)) { continue }
        $content = @(Get-Content -LiteralPath $f -Tail $Lines -ErrorAction SilentlyContinue)
        if ($content.Count -eq 0) { continue }
        Write-Host ("         ---- {0}{1} ----" -f $Name, $suffix) -ForegroundColor DarkYellow
        foreach ($line in $content) { Write-Host ("         " + $line) -ForegroundColor DarkGray }
    }
}

# ---------------------------------------------------------------- 主流程
$started = @{}
$failed  = New-Object System.Collections.Generic.List[string]

Show-Banner

foreach ($d in @($RunDir, $LogDir)) {
    if (-not (Test-Path -LiteralPath $d)) {
        New-Item -ItemType Directory -Path $d -Force | Out-Null
    }
}

if (-not (Test-Path -LiteralPath $WebDir) -or
    -not (Test-Path -LiteralPath $AiDir)  -or
    -not (Test-Path -LiteralPath $JavaDir)) {
    Write-Host '  [!!] 项目目录不完整：需要 StudyMate / studymate-ai / studymate-web 三个子目录。' -ForegroundColor Red
    Write-Host ("       当前识别到的根目录：{0}" -f $Root) -ForegroundColor Red
    if (-not $KeepOpen) { Read-Host '按回车键退出' | Out-Null }
    exit 1
}

$javaExe   = Resolve-Java
$nodeExe   = Resolve-Exe 'node.exe'
$jarPath   = Join-Path $JavaDir 'target\StudyMate-0.0.1-SNAPSHOT.jar'
$pythonPick = Resolve-Python
$pythonExe = $pythonPick.Exe

Step 1 4 '检查运行环境'
if (Test-Port 3306) {
    Ok 'MySQL 已在 3306 端口运行'
} else {
    Warn 'MySQL(3306) 未运行，尝试启动 MySQL80 服务 ...'
    try { Start-Service -Name 'MySQL80' -ErrorAction Stop } catch {
        Warn '无权启动 MySQL80 服务，请手动启动 MySQL 后重试'
    }
    if (Wait-Port 3306 25) { Ok 'MySQL 已启动' }
    else { Warn 'MySQL 未就绪，后端大概率会启动失败（可先手动启动 MySQL）' }
}

if ($javaExe) { Ok ('Java   : ' + $javaExe) }
if ($nodeExe) { Ok ('Node   : ' + $nodeExe) }
if ($pythonExe) { Ok ('Python : {0}（{1}）' -f $pythonExe, $pythonPick.Label) }
if ($pythonPick.VenvBroken) {
    Warn '.venv 不可用（多为从其他电脑拷贝、pyvenv.cfg 里的解释器路径已失效），已自动改用上面的解释器'
}

$envMissing = @()
if (-not $javaExe)                 { $envMissing += '未找到 java（需 JDK 21+，并加入 PATH 或设置 JAVA_HOME）' }
if (-not $nodeExe)                 { $envMissing += '未找到 node（需 Node.js 18+）' }
if (-not $pythonExe)               { $envMissing += '未找到装齐依赖的 Python（fastapi / uvicorn / pypdf / python-docx / openai / numpy）' }
if (-not (Test-Path -LiteralPath $jarPath)) { $envMissing += ('缺少后端 jar：' + $jarPath) }
if (-not (Test-Path -LiteralPath (Join-Path $WebDir 'node_modules\vite\bin\vite.js'))) {
    $envMissing += '前端依赖缺失，请先在 studymate-web 执行 npm install'
}

if ($envMissing.Count -gt 0) {
    foreach ($m in $envMissing) { Warn $m }
    Write-Host ''
    Write-Host '  [!!] 环境检查未通过，已中止启动。' -ForegroundColor Red
    if (-not $KeepOpen) { Read-Host '按回车键退出' | Out-Null }
    exit 1
}
Ok 'java / node / python / 前端依赖 均已就绪'

# ---- Python AI 服务 -------------------------------------------------------
Step 2 4 '启动 Python AI 服务（端口 8000）'
if (Test-Port 8000) {
    Ok '已在运行，跳过'
} else {
    try {
        $p = Start-App 'ai' $pythonExe @('-u', 'run.py') $AiDir
        $started['ai'] = $p.Id
        Info ("进程 PID {0}，等待 /health 就绪 ..." -f $p.Id)
        if (Wait-Http 'http://127.0.0.1:8000/health' 90) {
            Ok 'AI 服务已就绪 http://127.0.0.1:8000/health'
        } else {
            Warn 'AI 服务 90 秒内未就绪'
            $failed.Add('ai')
        }
    } catch {
        Warn ('启动失败：' + $_.Exception.Message)
        $failed.Add('ai')
    }
}

# ---- Java 后端 ------------------------------------------------------------
Step 3 4 '启动 Java 后端（端口 8080，连接 MySQL）'
if (Test-Port 8080) {
    Ok '已在运行，跳过'
} else {
    try {
        $p = Start-App 'java' $javaExe @('-jar', ('"' + $jarPath + '"')) $JavaDir
        $started['java'] = $p.Id
        Info ("进程 PID {0}，等待 8080 端口就绪 ..." -f $p.Id)
        if (Wait-Port 8080 150) {
            Ok '后端已就绪 http://127.0.0.1:8080'
        } else {
            Warn '后端 150 秒内未就绪'
            $failed.Add('java')
        }
    } catch {
        Warn ('启动失败：' + $_.Exception.Message)
        $failed.Add('java')
    }
}

# ---- 前端 -----------------------------------------------------------------
Step 4 4 '启动前端开发服务器（端口 5173）'
if (Test-Port 5173) {
    Ok '已在运行，跳过'
} else {
    try {
        $viteJs = Join-Path $WebDir 'node_modules\vite\bin\vite.js'
        $viteCfg = Join-Path $WebDir 'vite.launcher.config.js'
        $viteArgs = @(('"' + $viteJs + '"'), '--config', ('"' + $viteCfg + '"'), '--port', '5173', '--strictPort', '--host', '127.0.0.1')
        $p = Start-App 'web' $nodeExe $viteArgs $WebDir
        $started['web'] = $p.Id
        Info ("进程 PID {0}，等待页面就绪 ..." -f $p.Id)
        if (Wait-Http $Url 90) {
            Ok ('页面已就绪 ' + $Url)
        } else {
            Warn '前端 90 秒内未就绪'
            $failed.Add('web')
        }
    } catch {
        Warn ('启动失败：' + $_.Exception.Message)
        $failed.Add('web')
    }
}

# ---- 记录 PID，便于停止脚本回收 -------------------------------------------
# 全部服务本来就在运行时不要覆盖，避免把上一轮记录的 PID 冲掉
if ($started.Count -gt 0) {
    try {
        $started | ConvertTo-Json | Set-Content -LiteralPath $PidFile -Encoding UTF8
    } catch { }
}

# ---- 结果 -----------------------------------------------------------------
if ($failed.Count -gt 0) {
    Write-Host ''
    Write-Host '  ------------------------------------------------------------' -ForegroundColor Red
    Write-Host '   [!!] 有服务启动失败，请根据下面的日志排查：' -ForegroundColor Red
    Write-Host '  ------------------------------------------------------------' -ForegroundColor Red
    foreach ($name in $failed) { Show-LogTail $name }
    Write-Host ''
    Info ('完整日志目录：' + $LogDir)

    $pageOk = ($failed -notcontains 'java') -and ($failed -notcontains 'web')
    if ($pageOk) {
        Warn '后端与前端已就绪，页面仍可打开；依赖 AI 服务的功能（问答 / 出题 / 总结）会暂不可用。'
        if (-not $NoBrowser) {
            try { Start-Process $Url } catch { }
        }
    }
    if (-not $KeepOpen) { Read-Host '按回车键退出' | Out-Null }
    exit 1
}

Write-Host ''
Write-Host '  ------------------------------------------------------------' -ForegroundColor Green
Write-Host ('   [OK] 智学伴已启动： ' + $Url) -ForegroundColor Green
Write-Host '  ------------------------------------------------------------' -ForegroundColor Green
Info '停止服务：双击 launcher\stop-studymate.bat'
Info '查看日志：.runtime\logs\'

if (-not $NoBrowser) {
    try {
        Start-Process $Url
        Info '已用默认浏览器打开页面'
    } catch {
        Warn ('浏览器未能自动打开，请手动访问 ' + $Url)
    }
}

if ($KeepOpen) {
    Write-Host ''
    Read-Host '按回车键关闭本窗口（服务继续在后台运行）' | Out-Null
    exit 0
}

Write-Host ''
Info '本窗口 4 秒后自动关闭，服务会继续在后台运行。'
Start-Sleep -Seconds 4
exit 0
