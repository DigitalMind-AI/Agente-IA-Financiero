@echo off
REM ============================================================================
REM Install openpyxl and restart the app
REM ============================================================================

echo.
echo 📦 Installing openpyxl for Excel export...
pip install openpyxl==3.1.2 -q

echo ✅ Installation complete!
echo.
echo 🚀 Starting Financial AI Assistant with download features...
echo.

set PYTHONPATH=%cd%
streamlit run src/ui/app.py

if errorlevel 1 (
    echo.
    echo ❌ Error occurred. Press any key to continue...
    pause
)
