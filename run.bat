@echo off
REM run.bat — set up venv and launch SpecBuilder (Windows)

setlocal enabledelayedexpansion

set SCRIPT_DIR=%~dp0
set VENV_DIR=%SCRIPT_DIR%.venv
set PYTHON=%VENV_DIR%\Scripts\python.exe

cd /d "%SCRIPT_DIR%"

REM Create venv if it doesn't exist
if not exist "%PYTHON%" (
    echo Creating virtual environment at .venv ...
    python -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo ERROR: Could not create virtual environment.
        echo Make sure Python 3.11+ is installed and on your PATH.
        pause
        exit /b 1
    )
)

REM Install / upgrade dependencies
echo Installing dependencies ...
"%PYTHON%" -m pip install --quiet --upgrade pip
"%PYTHON%" -m pip install --quiet -r specbuilder\requirements.txt
if errorlevel 1 (
    echo ERROR: Dependency installation failed.
    pause
    exit /b 1
)

echo Launching SpecBuilder ...
"%PYTHON%" specbuilder\main.py
