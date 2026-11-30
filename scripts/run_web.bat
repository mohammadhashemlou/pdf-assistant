@echo off
REM Next.js frontend. Start run_api.bat first — this one proxies /api to it.
cd /d "%~dp0..\web"
if not exist "node_modules" (
  echo Installing frontend dependencies...
  call npm install
)
echo Web on http://localhost:3000
call npm run dev
