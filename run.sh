#!/bin/bash
# ============================================================================
# Financial AI Assistant - Startup Script for Unix/Linux/macOS
# ============================================================================
# This script sets up the environment and runs the Streamlit application
# ============================================================================

set -e

echo ""
echo "📊 Financial AI Assistant Startup"
echo "============================================================================"
echo ""

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "❌ Error: .env file not found!"
    echo ""
    echo "Please create a .env file based on .env.example:"
    echo "  cp .env.example .env"
    echo "  (then edit .env with your settings)"
    echo ""
    exit 1
fi

echo "✅ Configuration file found (.env)"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python3 is not installed"
    echo ""
    echo "Please install Python 3.9 or higher"
    echo ""
    exit 1
fi

PYTHON_VER=$(python3 --version)
echo "✅ $PYTHON_VER found"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo ""
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
fi

# Activate virtual environment
echo ""
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install/update dependencies
echo ""
echo "📥 Installing dependencies..."
pip install --upgrade pip setuptools wheel > /dev/null 2>&1
pip install -q -r requirements.txt
echo "✅ Dependencies installed"

# Set Python path
export PYTHONPATH="${PWD}"

# Start the application
echo ""
echo "🚀 Starting Financial AI Assistant..."
echo ""
echo "The application will open at: http://localhost:8501"
echo "Press Ctrl+C to stop the server"
echo ""
echo "============================================================================"
echo ""

streamlit run src/ui/app.py
