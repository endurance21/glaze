# Installation Breakdown: Image vs Runtime

This document explains what is installed **during Docker image build** vs **at container runtime**.

## 📦 Installed in Docker Image (Build Time)

### System Dependencies
- ✅ **curl** - For downloading Ollama and other tools
- ✅ **procps** - For process management (pkill, pgrep)
- ✅ **Python 3.12** - Base Python runtime (from `python:3.12-slim`)

### Development Tools
- ✅ **uv** - Python package manager (installed via official installer)
- ✅ **Node.js 20** - Only in frontend builder stage (not in final image)

### Frontend
- ✅ **Frontend build artifacts** (`/app/dist`) - Production-ready React app
- ❌ **node_modules** - Removed after build to save space
- ❌ **npm cache** - Cleaned after build

### Backend Python Dependencies
All Python packages from `pyproject.toml` are installed via `uv sync --no-dev`:
- ✅ **FastAPI** - Web framework
- ✅ **Uvicorn** - ASGI server
- ✅ **Pinecone** - Vector database client
- ✅ **LangChain** - LLM framework
- ✅ **LangGraph** - Agent orchestration
- ✅ **Tavily** - Web search
- ✅ **Supabase** - Database client
- ✅ **pypdf** - PDF processing
- ✅ **sentence-transformers** - Embeddings
- ✅ All other dependencies from `pyproject.toml`

### Application Code
- ✅ **Backend source code** (`/app/backend/app/`)
- ✅ **Backend scripts** (`/app/backend/scripts/`)
- ✅ **Backend configuration** (`pyproject.toml`, `uv.lock`)

### What's NOT in the Image (to save space)
- ❌ **Ollama binary** - Installed at runtime
- ❌ **Ollama models** - Downloaded at runtime
- ❌ **Dev dependencies** - Skipped with `--no-dev`
- ❌ **Python test files** - Removed from installed packages
- ❌ **Python cache files** - Cleaned (`__pycache__`, `.pyc`, etc.)
- ❌ **Documentation files** - Excluded via `.dockerignore`

---

## 🚀 Installed at Runtime (Container Startup)

The `start_with_ollama.sh` script handles runtime installation:

### Ollama Installation
- ✅ **Ollama binary** - Downloaded and installed if not present
  - Installs via: `curl -fsSL https://ollama.com/install.sh | sh`
  - Falls back to manual download if install script fails
  - Size: ~100-200 MB

### Ollama Models (Downloaded on First Startup)
- ✅ **nomic-embed-text** - Embedding model (~150 MB)
  - Used for generating document embeddings
  - Downloaded if not already present
  
- ✅ **qwen2.5:0.5b** (or `OLLAMA_MODEL` env var) - Chat LLM model (~300 MB)
  - Used for chat responses
  - Default: `qwen2.5:0.5b` (ultra-lightweight)
  - Can be overridden with `OLLAMA_MODEL` environment variable

### Runtime Services Started
- ✅ **Ollama service** - Started in background on port 11434
- ✅ **FastAPI application** - Started via uvicorn on port 5001

---

## 📊 Size Impact

### Image Size (Build Time)
- **Base image**: ~150 MB (python:3.12-slim)
- **System packages**: ~10 MB (curl, procps)
- **uv**: ~5 MB
- **Python dependencies**: ~1-2 GB (LangChain, Pinecone, etc.)
- **Frontend build**: ~5-10 MB
- **Application code**: ~5 MB
- **Total image size**: ~1.5-2.5 GB (optimized)

### Runtime Additions (First Startup)
- **Ollama binary**: ~100-200 MB
- **nomic-embed-text model**: ~150 MB
- **qwen2.5:0.5b model**: ~300 MB
- **Total runtime additions**: ~550-650 MB

### Total Container Size (After First Run)
- **Image**: ~1.5-2.5 GB
- **Runtime additions**: ~550-650 MB
- **Total**: ~2-3 GB

---

## ⚡ Performance Impact

### Build Time
- **Without Ollama/Models**: Faster builds (~5-10 minutes)
- **With Ollama/Models**: Slower builds (~15-20 minutes) + larger image

### First Container Startup
- **Ollama installation**: ~30-60 seconds
- **Model downloads**: ~2-5 minutes (depends on network speed)
- **Total first startup**: ~3-6 minutes

### Subsequent Container Starts
- **If models are cached** (via volume): ~10-30 seconds
- **If models need re-download**: ~2-5 minutes

---

## 🔧 Configuration

### Environment Variables (Runtime)
- `OLLAMA_MODEL` - Override default model (default: `qwen2.5:0.5b`)
- `OLLAMA_EMBEDDING_MODEL` - Override embedding model (default: `nomic-embed-text`)
- `OLLAMA_BASE_URL` - Use remote Ollama instance (default: `http://localhost:11434`)

### Volumes (Recommended for Production)
- `/root/.ollama` - Persist Ollama models between container restarts
  ```bash
  docker run -v ollama-data:/root/.ollama ...
  ```

---

## 🎯 Why This Approach?

### Benefits
1. **Smaller image size** - Models not baked into image
2. **Faster builds** - No model downloads during build
3. **Flexibility** - Can change models via environment variables
4. **Easier updates** - Update models without rebuilding image

### Trade-offs
1. **Slower first startup** - Models download on first run
2. **Network required** - First startup needs internet for model downloads
3. **Temporary storage** - Models stored in container (unless using volumes)

---

## 📝 Summary

| Component | Build Time | Runtime | Size Impact |
|-----------|------------|---------|-------------|
| Python + Dependencies | ✅ | ❌ | ~1-2 GB |
| Frontend Build | ✅ | ❌ | ~5-10 MB |
| Ollama Binary | ❌ | ✅ | ~100-200 MB |
| Ollama Models | ❌ | ✅ | ~450-500 MB |
| Application Code | ✅ | ❌ | ~5 MB |

**Total Image**: ~1.5-2.5 GB  
**Runtime Additions**: ~550-650 MB  
**Total Container**: ~2-3 GB






