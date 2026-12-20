@echo off
setlocal
cd /d "%~dp0" || exit /b 1
"python\python.exe" -X utf8 setup_local.py --repair
set "rc=%errorlevel%"
pause
exit /b %rc%
