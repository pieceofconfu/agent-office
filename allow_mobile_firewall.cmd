@echo off
rem Ajan Ofisi v2 - mobil erisim icin Windows guvenlik duvari kurali.
rem 8766/TCP portunu yalnizca yerel alt agdan (telefon) gelen baglantilara acar.
rem Yonetici izni (UAC) ister.
setlocal
title Ajan Ofisi v2 - Mobil firewall

net session >nul 2>&1
if not "%errorlevel%"=="0" (
    echo Yonetici izni isteniyor...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

echo [1/2] Eski kural varsa kaldiriliyor...
netsh advfirewall firewall delete rule name="Ajan Ofisi v2 8766" >nul 2>&1

echo [2/2] 8766 TCP kurali ekleniyor (yerel alt ag)...
netsh advfirewall firewall add rule name="Ajan Ofisi v2 8766" dir=in action=allow protocol=TCP localport=8766 remoteip=localsubnet profile=private,public
if errorlevel 1 (
    echo [HATA] Kural eklenemedi.
) else (
    echo [OK] Telefon ayni Wi-Fi agindayken 8766 portuna erisebilir.
    echo      Kaldirmak icin: netsh advfirewall firewall delete rule name="Ajan Ofisi v2 8766"
)
echo.
pause
endlocal
