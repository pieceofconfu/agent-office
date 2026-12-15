# Ajan Ofisi - canli mod baslatici
# Kullanim: .\run_live.ps1 --open
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$hasApiKey = [bool]$env:ANTHROPIC_API_KEY
$hasGateway = ([bool]$env:ANTHROPIC_AUTH_TOKEN) -and ([bool]$env:ANTHROPIC_BASE_URL)

if (-not $hasApiKey -and -not $hasGateway) {
    Write-Host "[HATA] Kimlik dogrulama bulunamadi." -ForegroundColor Red
    Write-Host '  Secenek 1 (onerilen): $env:ANTHROPIC_API_KEY = "sk-ant-..."'
    Write-Host '  Secenek 2 (ag gecidi): $env:ANTHROPIC_BASE_URL + $env:ANTHROPIC_AUTH_TOKEN'
    Write-Host '  Ag gecidi kullaniyorsan: $env:AGENT_OFFICE_MODEL = "<model-id>"'
    exit 1
}

if ($hasGateway -and -not $hasApiKey -and -not $env:AGENT_OFFICE_MODEL) {
    Write-Host "[UYARI] Ag gecidi kullaniliyor ama AGENT_OFFICE_MODEL tanimli degil." -ForegroundColor Yellow
    Write-Host "        Ornek: `$env:AGENT_OFFICE_MODEL = `"deepseek-v4.1-flash`""
}

& "$PSScriptRoot\.venv\Scripts\python.exe" "$PSScriptRoot\agent_office.py" --mode live @args
