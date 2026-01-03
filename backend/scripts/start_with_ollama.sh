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

# Start Ollama in background if not already running
# Check if Ollama is running by testing the API endpoint
if ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "🔧 Starting Ollama service..."
    ollama serve > /tmp/ollama.log 2>&1 &
    OLLAMA_PID=$!
    echo "Ollama PID: $OLLAMA_PID"
    
    # Wait for Ollama to be ready
    echo "⏳ Waiting for Ollama to start..."
    MAX_WAIT=60
    OLLAMA_READY=false
    for i in $(seq 1 $MAX_WAIT); do
        if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
            echo "✅ Ollama is running and responding"
            OLLAMA_READY=true
            break
        fi
        if [ $i -eq $MAX_WAIT ]; then
            echo "❌ Ollama failed to start after $MAX_WAIT seconds"
            echo "Last 50 lines of Ollama log:"
            tail -50 /tmp/ollama.log 2>/dev/null || echo "No log file found"
            echo ""
            echo "⚠️ Continuing anyway - but chat may not work until Ollama is ready"
            OLLAMA_READY=false
            break
        fi
        sleep 1
    done
    
    if [ "$OLLAMA_READY" = false ]; then
        echo "⚠️ WARNING: Ollama may not be ready. Chat functionality may not work."
        echo "Check Ollama logs: tail -f /tmp/ollama.log"
    fi
    
    # Pull models if not already present (WAIT for them to complete)
    echo "📥 Checking for required models..."
    
    # Check if nomic-embed-text exists
    if ! ollama list 2>/dev/null | grep -q "nomic-embed-text"; then
        echo "📥 Pulling nomic-embed-text (this may take a few minutes)..."
        ollama pull nomic-embed-text || {
            echo "❌ Failed to pull nomic-embed-text"
            echo "⚠️ Continuing anyway - embedding model will download on first use"
        }
        echo "✅ nomic-embed-text ready"
    else
        echo "✅ nomic-embed-text already available"
    fi
    
    # Get model name from environment variable or use default
    OLLAMA_MODEL="${OLLAMA_MODEL:-qwen2.5:0.5b}"
    echo "📋 Using LLM model: $OLLAMA_MODEL"
    
    # Check if the model exists
    if ! ollama list 2>/dev/null | grep -q "$OLLAMA_MODEL"; then
        echo "📥 Pulling $OLLAMA_MODEL (ultra-lightweight, ~0.3GB, very fast responses)..."
        ollama pull "$OLLAMA_MODEL" || {
            echo "❌ Failed to pull $OLLAMA_MODEL"
            echo "⚠️ Continuing anyway - LLM model will download on first use"
        }
        echo "✅ $OLLAMA_MODEL ready"
    else
        echo "✅ $OLLAMA_MODEL already available"
    fi
    
    # Verify models are actually available
    echo "🔍 Verifying models..."
    if ollama list 2>/dev/null | grep -q "nomic-embed-text" && ollama list 2>/dev/null | grep -q "$OLLAMA_MODEL"; then
        echo "✅ All models are ready!"
    else
        echo "⚠️ Some models may not be ready. First request may be slow."
    fi
    
    # Test Ollama connection with a simple API call
    echo "🧪 Testing Ollama connection..."
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "✅ Ollama API is responding"
    else
        echo "⚠️ Ollama API test failed, but continuing..."
    fi
else
    echo "✅ Ollama is already running"
fi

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

