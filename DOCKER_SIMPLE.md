# Simple Docker Setup (Dockerfile Only)

This guide shows how to run the application using just Docker commands, without docker-compose.

## Quick Start

### 1. Build the Image

```bash
./docker-build.sh
```

Or manually:
```bash
docker build -t personal-ai-assistant:latest .
```

### 2. Run the Container

**Option A: Using the script (recommended)**
```bash
./docker-run.sh
```

### 3. Stop the Container

**Option A: Using the script (recommended)**
```bash
./docker-stop.sh
```

**Option B: Manual docker stop**
```bash
docker stop personal-ai-assistant
```

**Option B: Manual docker run**

With `.env` file:
```bash
docker run -d \
  --name personal-ai-assistant \
  -p 0.0.0.0:5001:5001 \
  -v ollama-data:/root/.ollama \
  -v $(pwd)/resources:/app/resources \
  --env-file backend/.env \
  personal-ai-assistant:latest
```

With external environment variables:
```bash
docker run -d \
  --name personal-ai-assistant \
  -p 0.0.0.0:5001:5001 \
  -v ollama-data:/root/.ollama \
  -v $(pwd)/resources:/app/resources \
  -e PINECONE_API_KEY=your_key \
  -e PINECONE_INDEX_NAME=your_index \
  -e SUPABASE_URL=your_url \
  -e SUPABASE_KEY=your_key \
  -e SUPABASE_SERVICE_ROLE_KEY=your_service_key \
  -e PORT=5001 \
  -e ENVIRONMENT=production \
  personal-ai-assistant:latest
```

## Environment Variables

### Required Variables

These must be provided via one of the methods below:

- `PINECONE_API_KEY` - Your Pinecone API key
- `PINECONE_INDEX_NAME` - Your Pinecone index name  
- `SUPABASE_URL` - Your Supabase project URL
- `SUPABASE_KEY` - Your Supabase anon key
- `SUPABASE_SERVICE_ROLE_KEY` - Your Supabase service role key

### Optional Variables

- `TAVILY_API_KEY` - For web search
- `OLLAMA_BASE_URL` - Default: `http://localhost:11434`
- `OLLAMA_EMBEDDING_MODEL` - Default: `nomic-embed-text`
- `OLLAMA_MODEL` - Default: `llama3.1`
- `PORT` - Default: `5001`
- `ENVIRONMENT` - Default: `development`
- `CORS_ORIGINS_STR` - CORS origins (comma-separated)
- `AUTH_REDIRECT_URL` - Default: `http://localhost:5000/auth/callback`

## Methods to Provide Environment Variables

### Method 1: .env File (Local Development)

Create `backend/.env`:
```env
PINECONE_API_KEY=your_key
PINECONE_INDEX_NAME=your_index
SUPABASE_URL=your_url
SUPABASE_KEY=your_key
SUPABASE_SERVICE_ROLE_KEY=your_service_key
```

Then run:
```bash
docker run -d \
  --name personal-ai-assistant \
  -p 0.0.0.0:5001:5001 \
  -v ollama-data:/root/.ollama \
  -v $(pwd)/resources:/app/resources \
  --env-file backend/.env \
  personal-ai-assistant:latest
```

### Method 2: External Environment Variables (Production)

Export in your shell:
```bash
export PINECONE_API_KEY=your_key
export PINECONE_INDEX_NAME=your_index
export SUPABASE_URL=your_url
export SUPABASE_KEY=your_key
export SUPABASE_SERVICE_ROLE_KEY=your_service_key
```

Then run:
```bash
docker run -d \
  --name personal-ai-assistant \
  -p 0.0.0.0:5001:5001 \
  -v ollama-data:/root/.ollama \
  -v $(pwd)/resources:/app/resources \
  -e PINECONE_API_KEY \
  -e PINECONE_INDEX_NAME \
  -e SUPABASE_URL \
  -e SUPABASE_KEY \
  -e SUPABASE_SERVICE_ROLE_KEY \
  personal-ai-assistant:latest
```

Or use the script which automatically passes through exported variables:
```bash
export PINECONE_API_KEY=your_key
export PINECONE_INDEX_NAME=your_index
# ... export other vars ...
./docker-run.sh
```

### Method 3: Inline Environment Variables

```bash
docker run -d \
  --name personal-ai-assistant \
  -p 0.0.0.0:5001:5001 \
  -v ollama-data:/root/.ollama \
  -v $(pwd)/resources:/app/resources \
  -e PINECONE_API_KEY=your_key \
  -e PINECONE_INDEX_NAME=your_index \
  -e SUPABASE_URL=your_url \
  -e SUPABASE_KEY=your_key \
  -e SUPABASE_SERVICE_ROLE_KEY=your_service_key \
  personal-ai-assistant:latest
```

## Volumes

The container uses two volumes:

1. **Named volume `ollama-data`**: Persists Ollama models
   - Location: `/root/.ollama` in container
   - Created automatically if it doesn't exist

2. **Bind mount `./resources`**: For PDF uploads
   - Location: `./resources` on host -> `/app/resources` in container
   - Created automatically if it doesn't exist

## Port Binding

- **Host port**: `0.0.0.0:5001` (accessible from all interfaces)
- **Container port**: `5001`
- **Change port**: Set `PORT` environment variable or use `-p HOST_PORT:5001`

Example with custom port:
```bash
docker run -d \
  --name personal-ai-assistant \
  -p 0.0.0.0:8080:5001 \
  # ... rest of command
```

## Useful Commands

### Using Scripts (Recommended)

```bash
# Build image
./docker-build.sh

# Run container
./docker-run.sh

# Stop container
./docker-stop.sh

# Restart container
./docker-stop.sh && ./docker-run.sh
```

### Manual Docker Commands

```bash
# View logs
docker logs -f personal-ai-assistant

# Stop container
docker stop personal-ai-assistant
# Or use: ./docker-stop.sh

# Start stopped container
docker start personal-ai-assistant

# Remove container
docker rm -f personal-ai-assistant

# Execute shell in container
docker exec -it personal-ai-assistant /bin/bash

# Inspect container
docker inspect personal-ai-assistant

# View environment variables
docker exec personal-ai-assistant env

# Check container status
docker ps -a | grep personal-ai-assistant
```

## Troubleshooting

### Container exits immediately

Check logs:
```bash
docker logs personal-ai-assistant
```

Common issues:
- Missing required environment variables
- Port already in use
- Volume mount issues

### Environment variables not working

Verify variables are set:
```bash
docker exec personal-ai-assistant env | grep PINECONE
```

### Ollama models not persisting

Check volume:
```bash
docker volume inspect ollama-data
```

### Resources directory not accessible

Ensure directory exists and has correct permissions:
```bash
mkdir -p resources
chmod 755 resources
```

## Production Deployment

For production (Render, AWS, etc.):

1. Set environment variables in your platform's dashboard
2. Use the platform's Docker run command or deployment config
3. Ensure volumes are configured for persistence (if needed)

Example for Render:
```yaml
# render.yaml
services:
  - type: web
    name: personal-ai-assistant
    env: docker
    dockerfilePath: ./Dockerfile
    dockerContext: .
    envVars:
      - key: PINECONE_API_KEY
        sync: false
      - key: PINECONE_INDEX_NAME
        sync: false
      # ... other vars
```

