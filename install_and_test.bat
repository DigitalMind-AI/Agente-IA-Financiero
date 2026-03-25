@echo off
REM ============================================================================
REM Install python-dotenv and test the configuration
REM ============================================================================

echo.
echo 📦 Installing python-dotenv...
pip install python-dotenv==1.0.0 -q

echo ✅ Installation complete
echo.
echo 🧪 Running validation...
echo.

python validate.py

echo.
echo ============================================================================
echo If you see "ALL VALIDATIONS PASSED", everything is working!
echo ============================================================================
pause
