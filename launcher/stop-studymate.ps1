<#
    智学伴 StudyMate · 停止服务
    ------------------------------------------------------------------
    回收启动器拉起的三个后台服务（前端 5173 / Java 8080 / Python 8000）。
    只会结束命令行里带本项目路径的进程，不动其他程序。
#>
$ErrorActionPreference = 'SilentlyContinue'

$Root    = Split-Path -Parent $PSScriptRoot
$PidFile = Join-Path $Root '.runtime\services.json'
$Ports   = @(
    @{ Port = 5173; Name = '前端 (Vite)' },
    @{ Port = 8080; Name = 'Java 后端' },
    @{ Port = 8000; Name = 'Python AI' }
)

Write-Host ''
Write-Host '  ============================================================' -ForegroundColor DarkCyan
Write-Host '        智 学 伴   S t u d y M a t e   ——   停 止 服 务' -ForegroundColor Cyan
Write-Host '  ============================================================' -ForegroundColor DarkCyan
Write-Host ''

$ids = New-Object System.Collections.Generic.List[int]

if (Test-Path -LiteralPath $PidFile) {
    $state = Get-Content -LiteralPath $PidFile -Raw | ConvertFrom-Json
    foreach ($prop in $state.PSObject.Properties) {
        $value = 0
        if ([int]::TryParse([string]$prop.Value, [ref]$value) -and $value -gt 0) { $ids.Add($value) }
    }
}

foreach ($item in $Ports) {
    $conns = Get-NetTCPConnection -LocalPort $item.Port -State Listen -ErrorAction SilentlyContinue
    foreach ($conn in $conns) {
        $procId = [int]$conn.OwningProcess
        $proc = Get-CimInstance Win32_Process -Filter ('ProcessId={0}' -f $procId) -ErrorAction SilentlyContinue
        if (-not $proc) { continue }
        if ($proc.CommandLine -and ($proc.CommandLine -match '企业实践|studymate|StudyMate')) {
            $ids.Add($procId)
        } else {
            Write-Host ('  [!] 端口 {0} 被其他程序占用（PID {1}），已跳过' -f $item.Port, $procId) -ForegroundColor Yellow
        }
    }
}

$targets = $ids | Sort-Object -Unique
if (-not $targets) {
    Write-Host '  没有发现本项目的运行中服务。' -ForegroundColor Gray
} else {
    foreach ($procId in $targets) {
        $proc = Get-Process -Id $procId -ErrorAction SilentlyContinue
        if (-not $proc) { continue }
        Write-Host ('  · 结束 {0} (PID {1})' -f $proc.ProcessName, $procId) -ForegroundColor Gray
        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
    }
}

Start-Sleep -Milliseconds 1200

$left = @()
foreach ($item in $Ports) {
    if (Get-NetTCPConnection -LocalPort $item.Port -State Listen -ErrorAction SilentlyContinue) {
        $left += $item.Name
    }
}

Write-Host ''
if ($left.Count -eq 0) {
    Write-Host '  [OK] 三个服务均已停止（端口 5173 / 8080 / 8000 已释放）' -ForegroundColor Green
} else {
    Write-Host ('  [!] 以下端口仍在监听：{0}，可在任务管理器中手动结束。' -f ($left -join '、')) -ForegroundColor Yellow
}

Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
