# Docker Deployment Guide

This guide explains how to build and run the Personal AI Assistant using Docker.

## Quick Start

### Option 1: Using Helper Scripts (Recommended)

```bash
# Build the Docker image
./docker-build.sh

# Run the container
./docker-run.sh
```

### Option 2: Using Docker Compose

```bash
# Build and run
docker-compose up --build

# Or run in background
docker-compose up -d --build
```

### Option 3: Manual Docker Commands

```bash
# Build
docker build -t personal-ai-assistant:latest .

# Run
docker run -d \
  --name personal-ai-assistant \
  -p 5001:5001 \
  -v ollama-data:/root/.ollama \
  -v $(pwd)/resources:/app/resources \
  -e PINECONE_API_KEY=your_key \
  -e SUPABASE_URL=your_url \
  personal-ai-assistant:latest
```

## What's Included

The Docker image includes:
- ✅ Frontend (React + Vite) - built and served by FastAPI
- ✅ Backend (FastAPI) - Python 3.12 with uv
- ✅ Ollama - for embeddings and LLM
- ✅ Required models - downloaded on first use

## Environment Variables

Set environment variables in one of these ways:

### 1. Using .env file (Recommended)

Create `backend/.env`:
```bash
PINECONE_API_KEY=your_key
PINECONE_INDEX_NAME=rag-oss
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_key
SUPABASE_SERVICE_ROLE_KEY=your_service_key
TAVILY_API_KEY=your_key
OLLAMA_BASE_URL=http://localhost:11434
CORS_ORIGINS_STR=["http://localhost:5001"]
AUTH_REDIRECT_URL=http://localhost:5001/auth/callback
```

The `docker-run.sh` script automatically loads from `backend/.env`.

### 2. Using docker-compose.yml

Edit `docker-compose.yml` and uncomment/add environment variables.

### 3. Using -e flags

```bash
docker run -e PINECONE_API_KEY=your_key -e SUPABASE_URL=your_url ...
```

## Volumes

The Docker setup uses volumes for:
- **Ollama models**: `ollama-data` - persists models between container restarts
- **Resources**: `./resources` - for uploaded PDFs (mounted from host)

## First Startup

⚠️ **Important**: First startup takes 2-5 minutes because:
1. Ollama starts
2. Models download automatically (`nomic-embed-text` and `llama3.1`)
3. Backend initializes

You can monitor progress:
```bash
docker logs -f personal-ai-assistant
```

## Accessing the Application

Once running:
- **Frontend**: http://localhost:5001
- **Backend API**: http://localhost:5001/docs
- **Health Check**: http://localhost:5001/health

## Useful Commands

### View Logs
```bash
docker logs -f personal-ai-assistant
```

### Stop Container
```bash
docker stop personal-ai-assistant
```

### Start Container
```bash
docker start personal-ai-assistant
```

### Remove Container
```bash
docker rm -f personal-ai-assistant
```

### Access Shell
```bash
docker exec -it personal-ai-assistant /bin/bash
```

### Check Ollama Status
```bash
docker exec personal-ai-assistant ollama list
```

### Pull Models Manually
```bash
docker exec personal-ai-assistant ollama pull nomic-embed-text
docker exec personal-ai-assistant ollama pull llama3.1
```

## Troubleshooting

### Container Won't Start

1. **Check logs**:
   ```bash
   docker logs personal-ai-assistant
   ```

2. **Check if port is in use**:
   ```bash
   lsof -i :5001
   ```

3. **Verify environment variables**:
   ```bash
   docker exec personal-ai-assistant env | grep -E "PINECONE|SUPABASE"
   ```

### Ollama Not Starting

1. **Check Ollama logs**:
   ```bash
   docker exec personal-ai-assistant cat /tmp/ollama.log
   ```

2. **Manually start Ollama**:
   ```bash
   docker exec personal-ai-assistant ollama serve
   ```

### Models Not Downloading

1. **Check network connectivity**:
   ```bash
   docker exec personal-ai-assistant curl -I https://ollama.com
   ```

2. **Manually pull models**:
   ```bash
   docker exec personal-ai-assistant ollama pull nomic-embed-text
   docker exec personal-ai-assistant ollama pull llama3.1
   ```

### Out of Memory

If the container runs out of memory:
1. Increase Docker memory limit
2. Use smaller models
3. Use a remote Ollama instance

### Build Fails

1. **Clear Docker cache**:
   ```bash
   docker builder prune
   ```

2. **Rebuild without cache**:
   ```bash
   docker build --no-cache -t personal-ai-assistant:latest .
   ```

## Production Considerations

### Resource Requirements

- **Minimum**: 4GB RAM, 2 CPU cores
- **Recommended**: 8GB RAM, 4 CPU cores
- **For large models**: 16GB+ RAM

### Security

1. **Don't expose sensitive data**:
   - Use secrets management
   - Don't commit `.env` files
   - Use Docker secrets or environment variables

2. **Network security**:
   - Use reverse proxy (nginx/traefik)
   - Enable HTTPS
   - Restrict port access

### Scaling

For production:
1. Use Docker Swarm or Kubernetes
2. Separate Ollama to its own container/service
3. Use cloud storage for PDFs (S3, Supabase Storage)
4. Use managed databases (Supabase, RDS)

## Multi-Container Setup (Advanced)

For better separation, you can run Ollama in a separate container:

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  ollama:
    image: ollama/ollama:latest
    volumes:
      - ollama-data:/root/.ollama
    ports:
      - "11434:11434"

  app:
    build: .
    depends_on:
      - ollama
    environment:
      - OLLAMA_BASE_URL=http://ollama:11434
    # ... rest of config
```

## Building for Different Platforms

### ARM64 (Apple Silicon, Raspberry Pi)
```bash
docker build --platform linux/arm64 -t personal-ai-assistant:latest .
```

### AMD64 (Intel/AMD)
```bash
docker build --platform linux/amd64 -t personal-ai-assistant:latest .
```

## Next Steps

1. Build and test locally
2. Push to Docker Hub (optional)
3. Deploy to cloud (AWS ECS, Google Cloud Run, etc.)
4. Set up CI/CD for automated builds






