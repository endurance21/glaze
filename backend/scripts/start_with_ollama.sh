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
if ! pgrep -x "ollama" > /dev/null; then
    echo "🔧 Starting Ollama service..."
    ollama serve > /tmp/ollama.log 2>&1 &
    OLLAMA_PID=$!
    echo "Ollama PID: $OLLAMA_PID"
    
    # Wait for Ollama to be ready
    echo "⏳ Waiting for Ollama to start..."
    MAX_WAIT=60
    for i in $(seq 1 $MAX_WAIT); do
        if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
            echo "✅ Ollama is running"
            break
        fi
        if [ $i -eq $MAX_WAIT ]; then
            echo "❌ Ollama failed to start after $MAX_WAIT seconds"
            echo "Last 50 lines of Ollama log:"
            tail -50 /tmp/ollama.log 2>/dev/null || echo "No log file found"
            echo ""
            echo "⚠️ Continuing anyway - models will download on first use"
            break
        fi
        sleep 1
    done
    
    # Pull models if not already present (non-blocking)
    echo "📥 Checking for required models..."
    
    # Check if nomic-embed-text exists
    if ! ollama list 2>/dev/null | grep -q "nomic-embed-text"; then
        echo "📥 Pulling nomic-embed-text (this may take a few minutes)..."
        ollama pull nomic-embed-text &
    else
        echo "✅ nomic-embed-text already available"
    fi
    
    # Check if llama3.1 exists
    if ! ollama list 2>/dev/null | grep -q "llama3.1"; then
        echo "📥 Pulling llama3.1 (this may take several minutes)..."
        ollama pull llama3.1 &
    else
        echo "✅ llama3.1 already available"
    fi
    
    echo "ℹ️ Models are downloading in background. First request may be slow."
else
    echo "✅ Ollama is already running"
fi

# Start the FastAPI application
echo "🚀 Starting FastAPI application..."
# Change to backend directory if we're in project root
if [ -d "backend" ]; then
    cd backend
fi

# Use uv if available, otherwise use python directly
if command -v uv &> /dev/null; then
    exec uv run python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
elif [ -f "$HOME/.cargo/bin/uv" ]; then
    exec "$HOME/.cargo/bin/uv" run python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
else
    # Fallback to direct python (for environments where uv isn't available)
    exec python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
fi

