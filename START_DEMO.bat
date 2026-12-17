@echo off
title Miss Linda demo
cd /d "%~dp0"
set LINDA_SILENT=1
set PYTHONUTF8=1
start "" http://127.0.0.1:8012/studio/
python -m parlour.server
pause
