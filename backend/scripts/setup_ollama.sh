#!/bin/bash
# Setup script for Ollama on Render deployment

set -e

echo "🔧 Setting up Ollama..."

# Install Ollama
if ! command -v ollama &> /dev/null; then
    echo "📥 Installing Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh
else
    echo "✅ Ollama already installed"
fi

# Start Ollama in background
echo "🚀 Starting Ollama service..."
ollama serve &
OLLAMA_PID=$!

# Wait for Ollama to be ready
echo "⏳ Waiting for Ollama to start..."
sleep 5

# Check if Ollama is running
for i in {1..30}; do
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "✅ Ollama is running"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "❌ Ollama failed to start"
        exit 1
    fi
    sleep 1
done

# Pull required models
echo "📥 Pulling embedding model: nomic-embed-text..."
ollama pull nomic-embed-text || echo "⚠️ Failed to pull nomic-embed-text, will retry later"

echo "📥 Pulling LLM model: llama3.1..."
ollama pull llama3.1 || echo "⚠️ Failed to pull llama3.1, will retry later"

# Verify models
echo "📋 Installed models:"
ollama list

echo "✅ Ollama setup complete"
echo "Ollama PID: $OLLAMA_PID"

# Keep Ollama running in background
wait $OLLAMA_PID






