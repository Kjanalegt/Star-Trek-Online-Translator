@echo off
setlocal
cd /d "%~dp0" || goto fail
if not exist "python\python.exe" goto fail
"python\python.exe" -X utf8 setup_local.py --auto
if "%errorlevel%"=="2" goto run
if errorlevel 1 goto fail
:run
"python\python.exe" -X utf8 live.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Lancement impossible. Extrayez tout le ZIP et relancez INSTALLER.bat.
pause
exit /b 1
