# Ollama Setup for Render Deployment

This guide explains how to ensure Ollama and the required models (Llama 3.1 and nomic-embed-text) are available on your Render deployment.

## Overview

Ollama is used for:
- **Embeddings**: `nomic-embed-text` model for document embeddings
- **LLM**: `llama3.1` model for chat responses

## Deployment Options

### Option 1: Install Ollama on Render (Current Setup)

The deployment is configured to:
1. Install Ollama during the build process
2. Start Ollama as a background service when the app starts
3. Pull required models automatically

**Pros:**
- Self-contained deployment
- No external dependencies
- Free to use

**Cons:**
- Uses more resources
- Slower startup time (model downloads)
- Models need to be re-downloaded on each deploy (unless cached)

### Option 2: Use Remote Ollama Instance (Recommended for Production)

Host Ollama on a separate server and point your app to it.

**Steps:**
1. Deploy Ollama on a VPS (DigitalOcean, AWS EC2, etc.) or use a managed service
2. Set `OLLAMA_BASE_URL` environment variable in Render to point to your Ollama instance
3. Ensure the Ollama instance has the required models:
   ```bash
   ollama pull nomic-embed-text
   ollama pull llama3.1
   ```

**Pros:**
- Faster app startup
- Models persist between deployments
- Can use more powerful hardware for LLM
- Better for production workloads

**Cons:**
- Requires separate server/service
- Additional cost

### Option 3: Use Alternative Cloud LLM Services

Replace Ollama with cloud-based alternatives:
- **Embeddings**: Use OpenAI, Cohere, or HuggingFace embeddings
- **LLM**: Use OpenAI GPT, Anthropic Claude, or other cloud LLMs

**Pros:**
- No infrastructure management
- Better performance and reliability
- Pay-per-use pricing

**Cons:**
- API costs
- Requires API keys
- Less privacy (data sent to third parties)

## Current Setup Details

The deployment uses **Option 1** with the following configuration:

### Build Process
- Installs `curl` (needed for Ollama installation)
- Installs Ollama via official install script
- Builds frontend and installs Python dependencies

### Startup Process
The `backend/scripts/start_with_ollama.sh` script:
1. Checks if Ollama is running
2. Starts Ollama in background if not running
3. Waits for Ollama to be ready (up to 30 seconds)
4. Pulls required models if not present:
   - `nomic-embed-text` (for embeddings)
   - `llama3.1` (for chat)
5. Starts the FastAPI application

### Environment Variables

Set in Render Dashboard:
- `OLLAMA_BASE_URL`: Defaults to `http://localhost:11434` (local instance)
- `OLLAMA_EMBEDDING_MODEL`: Defaults to `nomic-embed-text`
- `OLLAMA_MODEL`: Defaults to `llama3.1`

## Troubleshooting

### Ollama Not Starting

**Symptoms:**
- Errors in logs about Ollama connection
- Embeddings/LLM not working

**Solutions:**
1. Check Render logs for Ollama startup errors
2. Verify Ollama is installed: `which ollama` in build logs
3. Check if port 11434 is accessible
4. Review `/tmp/ollama.log` in startup script

### Models Not Downloading

**Symptoms:**
- Timeout errors when using embeddings/LLM
- "Model not found" errors

**Solutions:**
1. Check network connectivity in Render
2. Models download on first use - may take several minutes
3. Consider pre-downloading models in build process (add to buildCommand)
4. Use a remote Ollama instance with pre-downloaded models

### Slow Startup

**Symptoms:**
- App takes 2-5 minutes to start
- First request is slow

**Solutions:**
1. This is normal - models download on first use
2. Use a remote Ollama instance with pre-downloaded models
3. Consider using cloud LLM services for faster startup

### Memory Issues

**Symptoms:**
- App crashes or becomes unresponsive
- "Out of memory" errors

**Solutions:**
1. Upgrade Render plan (more RAM)
2. Use smaller models
3. Use a remote Ollama instance on a server with more RAM
4. Consider cloud LLM services

## Pre-downloading Models (Optional)

To speed up startup, you can pre-download models during build:

```yaml
buildCommand: |
  # Install system dependencies
  apt-get update && apt-get install -y curl || true
  # Install Ollama
  curl -fsSL https://ollama.com/install.sh | sh || echo "Ollama installation failed"
  # Start Ollama temporarily for model download
  ollama serve &
  sleep 10
  # Pull models
  ollama pull nomic-embed-text || true
  ollama pull llama3.1 || true
  # Stop Ollama (will restart during startup)
  pkill ollama || true
  # Build frontend
  npm install
  npm run build
  # Install Python dependencies
  pip install -r backend/requirements.txt
```

**Note**: This may not work on Render as the build environment is separate from runtime. Models are typically downloaded during startup instead.

## Using a Remote Ollama Instance

### Setup on VPS (DigitalOcean, AWS EC2, etc.)

1. **Install Ollama on VPS:**
   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   ```

2. **Start Ollama:**
   ```bash
   ollama serve
   ```

3. **Pull required models:**
   ```bash
   ollama pull nomic-embed-text
   ollama pull llama3.1
   ```

4. **Configure firewall** (if needed):
   - Allow port 11434 (or your custom port)

5. **Set in Render:**
   ```
   OLLAMA_BASE_URL=http://your-vps-ip:11434
   # Or with domain:
   OLLAMA_BASE_URL=https://ollama.yourdomain.com
   ```

### Using Docker (Alternative)

You can also run Ollama in Docker on your VPS:

```bash
docker run -d -v ollama:/root/.ollama -p 11434:11434 --name ollama ollama/ollama
docker exec -it ollama ollama pull nomic-embed-text
docker exec -it ollama ollama pull llama3.1
```

## Monitoring

### Check Ollama Status

In your Render service logs, you should see:
```
✅ Ollama is running
✅ nomic-embed-text already available
✅ llama3.1 already available
🚀 Starting FastAPI application...
```

### Verify Models

You can add a health check endpoint that verifies Ollama:

```python
@app.get("/health/ollama")
async def check_ollama():
    try:
        import requests
        response = requests.get(f"{settings.ollama_base_url}/api/tags", timeout=5)
        models = response.json().get("models", [])
        model_names = [m.get("name", "") for m in models]
        return {
            "status": "healthy",
            "ollama_url": settings.ollama_base_url,
            "models": model_names,
            "has_embedding_model": "nomic-embed-text" in str(model_names),
            "has_llm_model": "llama3.1" in str(model_names)
        }
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
```

## Recommendations

### For Development/Testing
- Use Option 1 (local Ollama on Render)
- Accept slower startup times

### For Production
- Use Option 2 (remote Ollama instance) or Option 3 (cloud LLM)
- Better performance and reliability
- Faster startup times
- More control over resources

### Cost Considerations
- **Local Ollama on Render**: Free (uses your Render resources)
- **Remote Ollama on VPS**: ~$5-20/month for a small VPS
- **Cloud LLM Services**: Pay-per-use, typically $0.001-0.01 per request

## Next Steps

1. Deploy with current setup (Option 1)
2. Monitor logs for Ollama startup
3. Test embeddings and LLM functionality
4. If issues occur, consider switching to remote Ollama or cloud services






