# Quick Start: Ollama on Render

## Current Setup

The deployment is configured to automatically install and run Ollama on Render. Here's what happens:

1. **During Startup**: The `start_with_ollama.sh` script:
   - Installs Ollama if not present
   - Starts Ollama as a background service
   - Downloads required models (`nomic-embed-text` and `llama3.1`) on first use

2. **First Request**: May be slow (2-5 minutes) as models download

3. **Subsequent Requests**: Fast, models are cached

## Important Notes

⚠️ **Render Limitations:**
- Render's free/starter plans have limited resources
- Ollama models are large (several GB)
- First startup may be slow
- Models may need to re-download on each deploy

✅ **Recommended for Production:**
- Use a remote Ollama instance (VPS, separate service)
- Or use cloud LLM services (OpenAI, Anthropic, etc.)

## Quick Setup

### Option A: Use Local Ollama (Current - Works Out of the Box)

No additional configuration needed! The app will:
- Install Ollama automatically
- Download models on first use
- Work after initial setup

**Just deploy and wait for first request to complete model downloads.**

### Option B: Use Remote Ollama Instance

1. **Deploy Ollama on a VPS** (DigitalOcean, AWS EC2, etc.):
   ```bash
   curl -fsSL https://ollama.com/install.sh | sh
   ollama serve
   ollama pull nomic-embed-text
   ollama pull llama3.1
   ```

2. **Set in Render Dashboard**:
   ```
   OLLAMA_BASE_URL=http://your-vps-ip:11434
   ```

3. **Deploy** - App will use remote Ollama instance

### Option C: Use Cloud LLM Services

Replace Ollama with cloud services (requires code changes):
- OpenAI for embeddings and LLM
- Anthropic Claude for LLM
- Cohere for embeddings

## Troubleshooting

### Models Not Downloading

**Symptom**: First request times out or fails

**Solution**: 
- Wait longer (models are large, 2-5 minutes)
- Check Render logs for download progress
- Consider using remote Ollama instance

### Ollama Installation Fails

**Symptom**: Errors about Ollama not found

**Solution**:
- Use remote Ollama instance (set `OLLAMA_BASE_URL`)
- Or use cloud LLM services
- Check Render logs for specific errors

### Out of Memory

**Symptom**: App crashes or becomes unresponsive

**Solution**:
- Upgrade Render plan (more RAM)
- Use remote Ollama instance
- Use smaller models or cloud services

## Verification

After deployment, check logs for:
```
✅ Ollama is running
📥 Pulling nomic-embed-text...
📥 Pulling llama3.1...
🚀 Starting FastAPI application...
```

## Next Steps

1. **Deploy** with current configuration
2. **Wait** for first request (models download)
3. **Test** embeddings and chat functionality
4. **Monitor** logs for any issues
5. **Consider** remote Ollama for production

For detailed information, see [OLLAMA_SETUP.md](./OLLAMA_SETUP.md)






