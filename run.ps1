# Ajan Ofisi v2 - baslatici
# Kullanim:
#   .\run.ps1                          # demo/auto modda baslat, tarayiciyi ac
#   .\run.ps1 --mode live --open       # canli mod
#   .\run.ps1 --host 0.0.0.0 --port 8765   # telefondan LAN erisimi
#   .\run.ps1 --host 0.0.0.0 --token sabit-anahtar
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ForwardArgs
)

$ErrorActionPreference = "Stop"
$ProjectDir = $PSScriptRoot
Set-Location $ProjectDir

function Find-Python {
    $local = Join-Path $ProjectDir ".venv\Scripts\python.exe"
    if (Test-Path $local) { return $local }
    $sibling = Join-Path (Split-Path $ProjectDir -Parent) "ajan-ofisi\.venv\Scripts\python.exe"
    if (Test-Path $sibling) { return $sibling }
    return "python"
}

$Python = Find-Python
$entry = Join-Path $ProjectDir "agent_office.py"

if (-not $ForwardArgs -or $ForwardArgs.Count -eq 0) {
    $ForwardArgs = @("--mode", "auto", "--open")
}

Write-Host "[AJAN OFISI v2] $Python" -ForegroundColor Cyan
Write-Host "[AJAN OFISI v2] agent_office.py $($ForwardArgs -join ' ')" -ForegroundColor DarkGray
& $Python $entry @ForwardArgs
$code = $LASTEXITCODE

if ($code -ne 0) {
    Write-Host ""
    Write-Host "[HATA] Ajan Ofisi kapandi (kod: $code)." -ForegroundColor Red
    Write-Host "       Proje venv'i: D:\Projects\ajan-ofisi\.venv" -ForegroundColor DarkGray
    if ($Host.Name -eq "ConsoleHost") { Read-Host "Kapatmak icin Enter'a basin" | Out-Null }
}
exit $code
