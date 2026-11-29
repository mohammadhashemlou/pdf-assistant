@echo off
rem Start the Ollama server with models stored inside this project.
rem Usage: double-click, or run scripts\run_ollama.bat from a terminal.

setlocal
for %%i in ("%~dp0..\models") do set "OLLAMA_MODELS=%%~fi"

if not exist "%OLLAMA_MODELS%" mkdir "%OLLAMA_MODELS%"

echo.
echo   OLLAMA_MODELS = %OLLAMA_MODELS%
echo   starting server on http://127.0.0.1:11434
echo   press Ctrl+C to stop
echo.

ollama serve
