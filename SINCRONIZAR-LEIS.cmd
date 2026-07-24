@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ambiente Python ausente. Abra esta pasta no Codex para preparar a .venv.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" "scripts\sync_corpus.py" --concorrencia 2
echo.
pause
endlocal
