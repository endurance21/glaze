#!/bin/bash
# Azure Web App startup script for Python FastAPI application
# Works with Oryx build system (uses antenv virtual environment)

# Azure automatically sets PORT environment variable
# Azure extracts files to /home/site/wwwroot
# Our structure: /home/site/wwwroot/backend/ contains the app code

# Change to backend directory where app code is located
cd /home/site/wwwroot/backend 2>/dev/null || cd backend 2>/dev/null || cd .

# Oryx creates a virtual environment at /tmp/antenv or in the app directory
# Check for Oryx's virtual environment first
if [ -d "/tmp/antenv" ]; then
    echo "✅ Using Oryx virtual environment: /tmp/antenv"
    PYTHON_CMD="/tmp/antenv/bin/python"
elif [ -d "antenv" ]; then
    echo "✅ Using Oryx virtual environment: antenv"
    PYTHON_CMD="antenv/bin/python"
elif [ -d ".venv" ]; then
    echo "✅ Using .venv virtual environment"
    PYTHON_CMD=".venv/bin/python"
elif [ -d "venv" ]; then
    echo "✅ Using venv virtual environment"
    PYTHON_CMD="venv/bin/python"
else
    echo "⚠️  No virtual environment found, using system python"
    PYTHON_CMD="python"
fi

# Start the application
echo "🚀 Starting application with $PYTHON_CMD..."
$PYTHON_CMD -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}

