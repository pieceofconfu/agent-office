# Ajan Ofisi v2 - masaustu baslaticisi (canli mod destekli)
# Kimlik bilgilerini once ortamdan, yoksa Claude ayar dosyasindan yukler.
# Kullanim:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\launch_live.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\launch_live.ps1 -Mode demo
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\launch_live.ps1 -Port 8766 -NoBrowser
param(
    [ValidateSet("auto", "live", "demo")]
    [string]$Mode = "auto",
    [int]$Port = 8766,
    [string]$BindHost = "127.0.0.1",
    [string]$Token = "",
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$ProjectDir = $PSScriptRoot
Set-Location $ProjectDir
try { $Host.UI.RawUI.WindowTitle = "Ajan Ofisi v2" } catch { }

# 1) Claude ayarlarindaki env blogunu (anahtar yoksa) surece yukle
function Load-ClaudeEnv {
    $configDir = $env:CLAUDE_CONFIG_DIR
    if (-not $configDir) { $configDir = Join-Path $HOME ".claude-evren" }
    $settingsFile = Join-Path $configDir "settings.json"
    if (-not (Test-Path -LiteralPath $settingsFile)) { return }
    try {
        $settings = Get-Content -LiteralPath $settingsFile -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($settings.env) {
            foreach ($prop in $settings.env.PSObject.Properties) {
                if (-not [Environment]::GetEnvironmentVariable($prop.Name)) {
                    [Environment]::SetEnvironmentVariable($prop.Name, [string]$prop.Value)
                }
            }
        }
    } catch {
        Write-Host "[UYARI] Claude ayar dosyasi okunamadi: $settingsFile" -ForegroundColor Yellow
    }
}
Load-ClaudeEnv

$hasKey = [bool]$env:ANTHROPIC_API_KEY
$hasGateway = ([bool]$env:ANTHROPIC_AUTH_TOKEN) -and ([bool]$env:ANTHROPIC_BASE_URL)

if (-not $env:AGENT_OFFICE_MODEL) {
    if ($env:ANTHROPIC_MODEL) {
        $env:AGENT_OFFICE_MODEL = $env:ANTHROPIC_MODEL
    } elseif ($hasGateway) {
        $env:AGENT_OFFICE_MODEL = "deepseek-v4.1-flash"
    }
}

$live = $false
if ($Mode -eq "live") { $live = $true }
elseif ($Mode -eq "demo") { $live = $false }
else { $live = ($hasKey -or $hasGateway) }
$modeLabel = if ($live) { "CANLI" } else { "DEMO" }

# 2) Ayni portta ofis zaten acik mi?
$query = ""
if ($Token) { $query = "?t=" + [uri]::EscapeDataString($Token) }
$browserUrl = "http://127.0.0.1:$Port/" + $query
try {
    $res = Invoke-WebRequest -Uri ("http://127.0.0.1:$Port/api/ping" + $query) -UseBasicParsing -TimeoutSec 2
    if ($res.StatusCode -eq 200) {
        $runningMode = "?"
        try { $runningMode = ($res.Content | ConvertFrom-Json).mode } catch { }
        if ($runningMode -eq "demo" -and $live) {
            Write-Host "[UYARI] $Port portunda DEMO modda bir ofis acik." -ForegroundColor Yellow
            Write-Host "        CANLI moda gecmek icin gorev cubugundaki 'Ajan Ofisi v2' konsolunu kapatip kisayolu yeniden ac." -ForegroundColor Yellow
        } else {
            Write-Host "[AJAN OFISI v2] Zaten calisiyor ($runningMode); tarayici aciliyor."
        }
        if (-not $NoBrowser) { Start-Process $browserUrl }
        Start-Sleep -Seconds 1
        exit 0
    }
} catch {
    # sunucu kapali; normal baslatmaya devam
}

# 3) Python'u bul (once bu klasorun venv'i, sonra eski projenin venv'i)
function Find-Python {
    $local = Join-Path $ProjectDir ".venv\Scripts\python.exe"
    if (Test-Path -LiteralPath $local) { return $local }
    $sibling = Join-Path (Split-Path $ProjectDir -Parent) "ajan-ofisi\.venv\Scripts\python.exe"
    if (Test-Path -LiteralPath $sibling) { return $sibling }
    return "python"
}

$Python = Find-Python
$entry = Join-Path $ProjectDir "agent_office.py"

Write-Host "=============================================================="
Write-Host ("  AJAN OFISI v2  -  Mod: " + $modeLabel)
if ($live) {
    if ($hasKey) { Write-Host "  Kimlik: ANTHROPIC_API_KEY" }
    else { Write-Host "  Kimlik: ANTHROPIC_AUTH_TOKEN + ANTHROPIC_BASE_URL (ag gecidi)" }
    if ($env:AGENT_OFFICE_MODEL) { Write-Host ("  Model : " + $env:AGENT_OFFICE_MODEL) }
} else {
    Write-Host "  Not   : Canli kimlik bilgisi bulunamadi; demo modda basliyor." -ForegroundColor Yellow
    Write-Host "          ANTHROPIC_API_KEY ya da ANTHROPIC_AUTH_TOKEN + ANTHROPIC_BASE_URL tanimlayin." -ForegroundColor Yellow
}
Write-Host "=============================================================="

$pyArgs = @($entry, "--mode", $(if ($live) { "live" } else { "demo" }), "--port", "$Port", "--host", $BindHost)
if ($Token) { $pyArgs += @("--token", $Token) }
if (-not $NoBrowser) { $pyArgs += "--open" }

& $Python @pyArgs
$code = $LASTEXITCODE

if ($code -ne 0) {
    Write-Host ""
    Write-Host "[HATA] Ajan Ofisi kapandi (kod: $code)." -ForegroundColor Red
    Write-Host "       Python: $Python" -ForegroundColor DarkGray
    Read-Host "Kapatmak icin Enter'a basin" | Out-Null
}
exit $code
