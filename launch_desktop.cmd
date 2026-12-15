@echo off
rem Masaustu kisayolunun hedefi.
rem Claude ayarlarindaki kimlik bilgilerini yukleyip 8766'da CANLI baslatir;
rem kimlik yoksa DEMO'ya duser. Zaten aciksa yalnizca tarayiciyi acar.
setlocal
title Ajan Ofisi v2

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0launch_live.ps1"

if errorlevel 1 pause
endlocal
