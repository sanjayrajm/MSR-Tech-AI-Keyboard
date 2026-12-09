@echo off
setlocal EnableExtensions
title MSR Tech AI Keyboard - Installer
cd /d "%~dp0"

echo.
echo ================================================
echo       MSR TECH AI KEYBOARD - INSTALLER
echo ================================================
echo.

REM Prefer Python 3.12, then 3.11. Python 3.13+ is not selected automatically.
set "PYTHON_CMD="
where py >nul 2>nul
if not errorlevel 1 (
    py -3.12 --version >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=py -3.12"
    if not defined PYTHON_CMD (
        py -3.11 --version >nul 2>nul
        if not errorlevel 1 set "PYTHON_CMD=py -3.11"
    )
)

if not defined PYTHON_CMD (
    where python >nul 2>nul
    if not errorlevel 1 (
        python -c "import sys; raise SystemExit(0 if sys.version_info[:2] in ((3,11),(3,12)) else 1)" >nul 2>nul
        if not errorlevel 1 set "PYTHON_CMD=python"
    )
)

if not defined PYTHON_CMD (
    echo [ERROR] Python 3.11 or 3.12 was not found.
    echo Install 64-bit Python 3.12 from https://www.python.org/downloads/
    echo Enable the Python Launcher or add Python to PATH, then run this file again.
    pause
    exit /b 1
)

echo [1/5] Using:
%PYTHON_CMD% --version
if errorlevel 1 goto :error

echo.
echo [2/5] Creating virtual environment...
if not exist ".venv\Scripts\python.exe" (
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 goto :error
) else (
    echo Existing .venv found; reusing it.
)

set "VENV_PY=%CD%\.venv\Scripts\python.exe"

echo.
echo Choose installation:
echo   1. Basic desktop app (recommended, smallest install)
echo   2. Full features (local AI, voice, browser, OCR, automation)
echo   3. Developer setup (tests and lint tools)
echo.
set /p "INSTALL_CHOICE=Enter 1, 2, or 3 [1]: "
if not defined INSTALL_CHOICE set "INSTALL_CHOICE=1"

echo.
echo [3/5] Upgrading pip...
"%VENV_PY%" -m pip install --upgrade pip
if errorlevel 1 goto :error

echo.
echo [4/5] Installing MSR Tech AI Keyboard...
if "%INSTALL_CHOICE%"=="1" (
    "%VENV_PY%" -m pip install -e .
) else if "%INSTALL_CHOICE%"=="2" (
    "%VENV_PY%" -m pip install -e ".[local-ai,speech,tts,whisper,automation,browser,screen,brightness]"
) else if "%INSTALL_CHOICE%"=="3" (
    "%VENV_PY%" -m pip install -e ".[dev]"
) else (
    echo [ERROR] Invalid choice.
    goto :error
)
if errorlevel 1 goto :error

if "%INSTALL_CHOICE%"=="2" (
    echo.
    echo Installing Chromium for the browser assistant...
    "%VENV_PY%" -m playwright install chromium
    if errorlevel 1 (
        echo [WARNING] Chromium installation failed. The app is installed,
        echo but the browser assistant may not work until Chromium is installed.
    )
)

echo.
echo [5/5] Verifying application import...
"%VENV_PY%" -c "from msr_ai_keyboard import __name__; print('Application package import: OK')"
if errorlevel 1 goto :error

echo.
echo ================================================
echo Installation completed successfully.
echo ================================================
echo.
echo To start the app, run:
echo   .venv\Scripts\python.exe -m msr_ai_keyboard
echo.
echo Or activate the environment with:
echo   .venv\Scripts\activate
echo.
echo Notes:
echo - The full install's llama-cpp-python package may need a compatible
echo   Windows wheel or Microsoft C++ Build Tools.
echo - GGUF, Vosk, Whisper, and Piper model files are not included.
echo - Tesseract OCR must be installed separately for screen OCR.
echo.
set /p "LAUNCH_APP=Start MSR Tech AI Keyboard now? (Y/N) [N]: "
if /I "%LAUNCH_APP%"=="Y" (
    "%VENV_PY%" -m msr_ai_keyboard
)
pause
exit /b 0

:error
echo.
echo [ERROR] Installation did not complete.
echo Read the error above. You can rerun install.bat after fixing it;
echo the existing .venv will be reused.
pause
exit /b 1
