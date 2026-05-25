@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo.
echo ========================================
echo   Polymer Sim Assistant - Starting...
echo ========================================
echo.

:: Change to script directory
cd /d "%~dp0"

:: Check if Python is available
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo.
    echo Please install Python 3.11 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

:: Check Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Found Python %PYTHON_VERSION%

:: Check if streamlit is installed
python -c "import streamlit" >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Streamlit is not installed.
    echo.
    echo Installing dependencies...
    echo.
    pip install -e ".[dev]"
    if %errorlevel% neq 0 (
        echo.
        echo [ERROR] Failed to install dependencies.
        echo Please run manually: pip install -e ".[dev]"
        echo.
        pause
        exit /b 1
    )
)

:: Check if psa package is installed
python -c "import psa" >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [WARNING] psa package not found. Installing in development mode...
    pip install -e .
    if %errorlevel% neq 0 (
        echo.
        echo [ERROR] Failed to install psa package.
        echo Please run manually: pip install -e .
        echo.
        pause
        exit /b 1
    )
)

echo.
echo Starting Polymer Sim Assistant...
echo The browser will open automatically.
echo Press Ctrl+C to stop the server.
echo.

:: Launch Streamlit app
python -m streamlit run src\psa\app\streamlit_app.py --server.port 8501 --server.headless false

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Failed to start the application.
    echo.
    pause
    exit /b 1
)

pause
