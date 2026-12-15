@echo off
rem Ajan Ofisi v2 - mobil / LAN baslaticisi
rem Telefonla ayni Wi-Fi'deyken calistir. Konsolda yazan LAN adresini telefonda ac.
rem Token .mobile_token dosyasinda saklanir; boylece her acilista degismez.
setlocal EnableExtensions
title Ajan Ofisi v2 - Mobil
set "PROJECT_DIR=%~dp0"
set "TOKEN_FILE=%PROJECT_DIR%.mobile_token"
set "PORT=8766"

set "PY=%PROJECT_DIR%.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%PROJECT_DIR%..\ajan-ofisi\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

if exist "%TOKEN_FILE%" goto have_token
"%PY%" -c "import secrets;print(secrets.token_urlsafe(24))" > "%TOKEN_FILE%" 2>nul
set /p TOKEN=<"%TOKEN_FILE%"
if not defined TOKEN (
    del "%TOKEN_FILE%" >nul 2>&1
    echo [HATA] Erisim anahtari uretilemedi. Python bulunamadi olabilir.
    pause
    exit /b 1
)
goto token_ready

:have_token
set /p TOKEN=<"%TOKEN_FILE%"

:token_ready
echo ==============================================================
echo   AJAN OFISI v2 - MOBIL
echo   Telefon ayni Wi-Fi aginda olmali.
echo   Konsolda "LAN : http://..." satirini telefonda ac.
echo   Anahtar: %TOKEN%
echo.
echo   Not: Windows agi "Genel/Public" ise telefon erisemez. Agi
echo   "Ozel/Private" yapin veya yonetici PowerShell'de:
echo   New-NetFirewallRule -DisplayName "Ajan Ofisi 8766" -Direction Inbound -Protocol TCP -LocalPort 8766 -Action Allow
echo ==============================================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_DIR%launch_live.ps1" -NoBrowser -Port %PORT% -BindHost 0.0.0.0 -Token "%TOKEN%"

if errorlevel 1 pause
endlocal
