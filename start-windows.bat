@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  python -m venv .venv
  if errorlevel 1 goto fail
)
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 goto fail
if not exist frontend\dist\index.html (
  echo Frontend build missing. Run npm ci and npm run build in frontend.
  goto fail
)
echo.
echo Open http://127.0.0.1:8000 in your browser.
echo Ctrl+C stops the local server.
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
pause
exit /b
:fail
echo Setup failed. See README.md for manual instructions.
pause
exit /b 1
