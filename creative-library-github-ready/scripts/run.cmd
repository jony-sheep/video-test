@echo off
setlocal

set "PROJECT_ROOT=%~dp0.."
pushd "%PROJECT_ROOT%" >nul

if not defined HF_ENDPOINT set "HF_ENDPOINT=https://hf-mirror.com"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -X utf8 "app\run.py" %*
) else (
    python -X utf8 "app\run.py" %*
)

set "EXIT_CODE=%ERRORLEVEL%"
popd >nul
endlocal & exit /b %EXIT_CODE%
