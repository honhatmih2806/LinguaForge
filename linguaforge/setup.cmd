@echo off
setlocal
cd /d "%~dp0"
echo Setting up LinguaForge...
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements-lock.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" scripts\fetch_open_data.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" scripts\import_open_data.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" scripts\import_minna_vocab.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" scripts\build_practice.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" download_kanji.py --all
if errorlevel 1 goto failed
pushd frontend
call npm.cmd ci
if errorlevel 1 goto npmfailed
call npm.cmd run build
if errorlevel 1 goto npmfailed
popd
echo Setup complete. Run start.cmd to open the app.
exit /b 0
:npmfailed
popd
:failed
echo Setup failed. Check the error above. Python 3.10+ and Node.js 22.12+ are required.
exit /b 1
