@echo off
rem Masaustu kisayolunu (yeniden) olusturur.
setlocal
title Ajan Ofisi v2 - kisayol
set "APP=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$app=$env:APP.TrimEnd('\'); $d=[Environment]::GetFolderPath('Desktop'); $ws=New-Object -ComObject WScript.Shell; $icon=((Join-Path $app 'ui\icon.ico')+',0'); $m=Join-Path $d 'Ajan Ofisi v2.lnk'; $s=$ws.CreateShortcut($m); $s.TargetPath=(Join-Path $app 'launch_desktop.cmd'); $s.WorkingDirectory=$app; $s.IconLocation=$icon; $s.Description='Ajan Ofisi v2 - canli ofis sahnesi'; $s.WindowStyle=7; $s.Save(); $mob=Join-Path $d 'Ajan Ofisi v2 - Mobil.lnk'; $s2=$ws.CreateShortcut($mob); $s2.TargetPath=(Join-Path $app 'run_mobile.cmd'); $s2.WorkingDirectory=$app; $s2.IconLocation=$icon; $s2.Description='Ajan Ofisi v2 - telefon/LAN baslatici'; $s2.WindowStyle=1; $s2.Save(); Write-Host ('Masaustu kisayolu: ' + $m); Write-Host ('Mobil kisayolu  : ' + $mob)"
if errorlevel 1 pause
endlocal
