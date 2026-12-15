# Ajan Ofisi - masaustu kisayolu baslaticisi
# Kullanim: powershell -NoProfile -ExecutionPolicy Bypass -File launch_ajan_ofisi.ps1
param(
    [int]$Port = 8765,
    [switch]$NoBrowser,
    [Parameter(ValueFromRemainingArguments = $true)] [string[]]$ForwardArgs
)

$ErrorActionPreference = "Stop"
$ProjectDir = $PSScriptRoot
Set-Location $ProjectDir

$Python = Join-Path $ProjectDir ".venv\Scripts\python.exe"
$Url = "http://127.0.0.1:$Port/"

function Show-Error([string]$Message, [string]$Detail = "") {
    Write-Host ""
    Write-Host "[HATA] $Message" -ForegroundColor Red
    if ($Detail) { Write-Host "       $Detail" -ForegroundColor DarkGray }
    Write-Host ""
    Read-Host "Kapatmak icin Enter'a basin"
    exit 1
}

# 1) Venv Python'u var mi? (SDK yalnizca burada kurulu)
if (-not (Test-Path $Python)) {
    Show-Error "Proje sanal ortami bulunamadi." "Beklenen: $Python"
}

# 2) Kimlik bilgilerini Claude Code ayar dosyasindan yukle (yoksa)
$hasKey = [bool]$env:ANTHROPIC_API_KEY
$hasGateway = ([bool]$env:ANTHROPIC_AUTH_TOKEN) -and ([bool]$env:ANTHROPIC_BASE_URL)

if (-not $hasKey -and -not $hasGateway) {
    $configDir = $env:CLAUDE_CONFIG_DIR
    if (-not $configDir) { $configDir = Join-Path $env:USERPROFILE ".claude-evren" }
    $settingsFile = Join-Path $configDir "settings.json"

    if (Test-Path $settingsFile) {
        try {
            $settings = Get-Content $settingsFile -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($settings.env) {
                foreach ($prop in $settings.env.PSObject.Properties) {
                    if (-not [Environment]::GetEnvironmentVariable($prop.Name)) {
                        [Environment]::SetEnvironmentVariable($prop.Name, [string]$prop.Value)
                    }
                }
            }
        } catch {
            Show-Error "Ayar dosyasi okunamadi." "$settingsFile - $($_.Exception.Message)"
        }
    }
}

$hasGateway = ([bool]$env:ANTHROPIC_AUTH_TOKEN) -and ([bool]$env:ANTHROPIC_BASE_URL)
if (-not [bool]$env:ANTHROPIC_API_KEY -and -not $hasGateway) {
    Show-Error "Kimlik dogrulama bulunamadi." "ANTHROPIC_API_KEY ya da ANTHROPIC_AUTH_TOKEN + ANTHROPIC_BASE_URL tanimlayin."
}

# 3) Ag gecidi modelini ajanlar icin varsayilan yap
if (-not $env:AGENT_OFFICE_MODEL) {
    if ($env:ANTHROPIC_MODEL) {
        $env:AGENT_OFFICE_MODEL = $env:ANTHROPIC_MODEL
    } elseif ($hasGateway) {
        $env:AGENT_OFFICE_MODEL = "deepseek-v4.1-flash"
    }
}

# 4) Ofis zaten aciksa yeni sunucu baslatma, sadece tarayiciyi ac
try {
    $response = Invoke-WebRequest -Uri "${Url}api/state" -UseBasicParsing -TimeoutSec 2
    if ($response.StatusCode -eq 200) {
        Write-Host "[OFIS] Zaten calisiyor, tarayici aciliyor: $Url" -ForegroundColor Green
        Start-Process $Url
        Start-Sleep -Seconds 2
        exit 0
    }
} catch {
    # Sunucu kapali; normal baslatmaya devam et
}

# 5) Ofisi canli modda baslat (tarayici --open ile acilir)
Write-Host "[OFIS] Ajan Ofisi baslatiliyor..." -ForegroundColor Cyan
$appArgs = @("--mode", "live", "--port", "$Port")
if (-not $NoBrowser) { $appArgs += "--open" }
if ($ForwardArgs) { $appArgs += $ForwardArgs }
& $Python (Join-Path $ProjectDir "agent_office.py") @appArgs
$code = $LASTEXITCODE

if ($code -ne 0) {
    Write-Host ""
    Write-Host "[HATA] Ajan Ofisi beklenmedik sekilde kapandi (kod: $code)." -ForegroundColor Red
    Read-Host "Kapatmak icin Enter'a basin"
}
exit $code
