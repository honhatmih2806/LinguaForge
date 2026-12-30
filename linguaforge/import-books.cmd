@echo off
setlocal
cd /d "%~dp0"
echo Preparing local OCR and indexing books from NihonGo\dataset...
".venv\Scripts\python.exe" scripts\bootstrap_ocr.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" scripts\index_local_books.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" scripts\render_powerpoint.py
if errorlevel 1 echo Native PowerPoint render unavailable. Existing PDF and PPTX previews remain usable.
".venv\Scripts\python.exe" scripts\index_local_books.py --ocr --workers 4
if errorlevel 1 goto failed
".venv\Scripts\python.exe" scripts\enrich_local_curriculum.py
if errorlevel 1 goto failed
echo Books imported. Open or refresh LinguaForge.
pause
exit /b 0
:failed
echo Import did not finish. See the error above. Your original files have not been changed.
pause
exit /b 1
