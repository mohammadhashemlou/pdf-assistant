@echo off
REM API server for the Next.js frontend. Keep this window open.
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Python environment not found. Run: python -m venv .venv ^&^& .venv\Scripts\pip install -r requirements.txt
  exit /b 1
)
echo API on http://127.0.0.1:8000  (docs at /docs)
.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
