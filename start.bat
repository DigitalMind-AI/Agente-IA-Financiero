@echo off
REM ============================================================================
REM Quick Fix: Run Streamlit with correct Python path
REM ============================================================================

echo.
echo 🚀 Starting Financial AI Assistant...
echo.

REM Set Python path to current directory
set PYTHONPATH=%cd%

REM Run Streamlit
streamlit run src/ui/app.py

REM If error, pause to show it
if errorlevel 1 (
    echo.
    echo ❌ Error occurred. Press any key to continue...
    pause
)
