@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
if not exist "frontend\dist\index.html" goto setup
goto run
:setup
call setup.cmd
if errorlevel 1 goto failed
:run
".venv\Scripts\python.exe" run.py
if errorlevel 1 goto failed
exit /b 0
:failed
pause
exit /b 1
