#!/bin/bash
# Start script that runs Ollama and then starts the FastAPI app

set -e

echo "🚀 Starting application with Ollama..."

# Install Ollama if not already installed
if ! command -v ollama &> /dev/null; then
    echo "📥 Installing Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh || {
        echo "⚠️ Failed to install Ollama via install script, trying alternative method..."
        # Alternative: Download and install manually
        curl -L https://ollama.com/download/ollama-linux-amd64 -o /tmp/ollama
        chmod +x /tmp/ollama
        sudo mv /tmp/ollama /usr/local/bin/ollama || mv /tmp/ollama /usr/local/bin/ollama || {
            echo "❌ Failed to install Ollama. Please use a remote Ollama instance or cloud LLM."
            echo "Set OLLAMA_BASE_URL environment variable to point to a remote Ollama instance."
            exit 1
        }
    }
fi

# Start Ollama in background if not already running (non-blocking)
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "🔧 Starting Ollama service in background..."
    ollama serve > /tmp/ollama.log 2>&1 &
fi

# Pull models in background (non-blocking)
(
    OLLAMA_MODEL="${OLLAMA_MODEL:-qwen2.5:0.5b}"
    sleep 5  # Give Ollama a moment to start
    if ! ollama list 2>/dev/null | grep -q "nomic-embed-text"; then
        ollama pull nomic-embed-text > /dev/null 2>&1 &
    fi
    if ! ollama list 2>/dev/null | grep -q "$OLLAMA_MODEL"; then
        ollama pull "$OLLAMA_MODEL" > /dev/null 2>&1 &
    fi
) &

# Start the FastAPI application
echo "🚀 Starting FastAPI application..."
# Change to backend directory if we're in project root
if [ -d "backend" ]; then
    cd backend
fi

# Check for uv and install if not found
UV_CMD=""
if command -v uv &> /dev/null; then
    UV_CMD="uv"
elif [ -f "$HOME/.cargo/bin/uv" ]; then
    UV_CMD="$HOME/.cargo/bin/uv"
else
    # Try to install uv
    echo "📥 uv not found. Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
    
    # Check again after installation
    if command -v uv &> /dev/null; then
        UV_CMD="uv"
    elif [ -f "$HOME/.cargo/bin/uv" ]; then
        UV_CMD="$HOME/.cargo/bin/uv"
    else
        echo "⚠️  Failed to install uv. Using python directly..."
        UV_CMD=""
    fi
fi


# Ensure PORT has a default
PORT="${PORT:-5001}"

# Start with uv's default .venv (recommended)
# uv sync creates .venv automatically with all dependencies
if [ -f ".venv/bin/python" ]; then
    echo "✅ Using .venv python"
    exec .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"
elif [ ! -z "$UV_CMD" ]; then
    echo "✅ Using uv run: $($UV_CMD --version 2>/dev/null || echo 'installed')"
    export PATH="$HOME/.local/bin:$PATH"
    exec $UV_CMD run python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"
else
    echo "⚠️  Using python directly (uv not available)"
    exec python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"
fi

