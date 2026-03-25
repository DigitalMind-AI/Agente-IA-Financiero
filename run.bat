@echo off
REM ============================================================================
REM Financial AI Assistant - Startup Script for Windows
REM ============================================================================
REM This script sets up the environment and runs the Streamlit application
REM ============================================================================

setlocal enabledelayedexpansion

echo.
echo 📊 Financial AI Assistant Startup
echo ============================================================================
echo.

REM Check if .env file exists
if not exist ".env" (
    echo ❌ Error: .env file not found!
    echo.
    echo Please create a .env file based on .env.example:
    echo   copy .env.example .env
    echo   (then edit .env with your settings)
    echo.
    pause
    exit /b 1
)

echo ✅ Configuration file found (.env)

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Python is not installed or not in PATH
    echo.
    echo Please install Python 3.9 or higher from https://www.python.org/
    echo.
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version') do set PYTHON_VER=%%i
echo ✅ %PYTHON_VER% found

REM Check if virtual environment exists
if not exist "venv\" (
    echo.
    echo 📦 Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ❌ Failed to create virtual environment
        pause
        exit /b 1
    )
    echo ✅ Virtual environment created
)

REM Activate virtual environment
echo.
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ❌ Failed to activate virtual environment
    pause
    exit /b 1
)

REM Install/update dependencies
echo.
echo 📥 Installing dependencies...
pip install --upgrade pip setuptools wheel >nul 2>&1
pip install -q -r requirements.txt
if errorlevel 1 (
    echo ❌ Failed to install dependencies
    echo.
    echo Run this to see detailed error:
    echo   pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)
echo ✅ Dependencies installed

REM Set Python path
set PYTHONPATH=%cd%

REM Start the application
echo.
echo 🚀 Starting Financial AI Assistant...
echo.
echo The application will open at: http://localhost:8501
echo Press Ctrl+C to stop the server
echo.
echo ============================================================================
echo.

streamlit run src/ui/app.py

if errorlevel 1 (
    echo.
    echo ❌ Application exited with error
    pause
)

endlocal
