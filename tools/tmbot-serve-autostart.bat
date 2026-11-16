@echo off
rem Starts the Terraforming Mars bot server, unless one is already running.
rem To run it at every logon, copy this file into the Startup folder (Win+R, shell:startup).
powershell -NoProfile -Command "if (Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*tmbot serve*' }) { exit 1 } else { exit 0 }"
if errorlevel 1 (
  echo tmbot serve is already running; not starting a second one.
  exit /b
)
cd /d C:\tm-bot-live
title tmbot serve (live, autostart)
set TMBOT_ARCHIVES=C:\tm-bot\archives
python -m tmbot serve
