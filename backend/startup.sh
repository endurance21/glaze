#!/bin/bash
# Azure Web App startup script for Python FastAPI application using uv

# Azure automatically sets PORT environment variable
# Azure extracts files to /home/site/wwwroot
# Our structure: /home/site/wwwroot/backend/ contains the app code

# Change to backend directory where app code is located
cd /home/site/wwwroot/backend 2>/dev/null || cd backend 2>/dev/null || cd .

# Install uv if not present
if ! command -v uv &> /dev/null; then
    echo "📥 Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
fi

# Use uv to sync dependencies from pyproject.toml (like local)
if [ -f "pyproject.toml" ]; then
    echo "📦 Syncing dependencies with uv..."
    if [ -f "uv.lock" ]; then
        uv sync --frozen || uv sync
    else
        uv sync
    fi
    # Use uv's virtual environment
    if [ -d ".venv" ]; then
        PYTHON_CMD=".venv/bin/python"
    elif [ -d "venv" ]; then
        PYTHON_CMD="venv/bin/python"
    else
        PYTHON_CMD="uv run python"
    fi
else
    echo "⚠️  pyproject.toml not found, using system python"
    PYTHON_CMD="python"
fi

# Start the application
echo "🚀 Starting application..."
$PYTHON_CMD -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}

