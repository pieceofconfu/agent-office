@echo off
rem Ajan Ofisi v2 - PowerShell betik politikasina takilmayan baslatici
rem Kullanim:
rem   run.cmd
rem   run.cmd --mode live --open
rem   run.cmd --host 0.0.0.0 --port 8765
setlocal
title Ajan Ofisi v2

set "PROJECT_DIR=%~dp0"
set "PY=%PROJECT_DIR%.venv\Scripts\python.exe"

if not exist "%PY%" set "PY=%PROJECT_DIR%..\ajan-ofisi\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

if "%~1"=="" (
    echo [AJAN OFISI v2] %PY%
    "%PY%" "%PROJECT_DIR%agent_office.py" --mode auto --open
) else (
    echo [AJAN OFISI v2] %PY%
    "%PY%" "%PROJECT_DIR%agent_office.py" %*
)

if errorlevel 1 (
    echo.
    echo [HATA] Ajan Ofisi kapandi.
    echo        Proje venv'i: D:\Projects\ajan-ofisi\.venv
    pause
)
endlocal
