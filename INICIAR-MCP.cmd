@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ambiente Python ausente. Abra esta pasta no Codex para preparar a .venv.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m mcp_juridico_brasil.server
endlocal
