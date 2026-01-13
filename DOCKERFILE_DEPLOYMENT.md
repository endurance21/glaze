# Dockerfile Self-Contained Deployment

This Dockerfile is self-contained and can be used directly for deployment without separate build/run scripts.

## Quick Start

### Build the Image

```bash
docker build -t personal-ai-assistant:latest .
```

Or with custom model:
```bash
docker build --build-arg OLLAMA_MODEL=llama3.2:1b -t personal-ai-assistant:latest .
```

### Run the Container

**Basic (minimal environment variables):**
```bash
docker run -d \
  -p 5001:5001 \
  -e PINECONE_API_KEY=your_key \
  -e PINECONE_INDEX_NAME=your_index \
  -e SUPABASE_URL=your_url \
  -e SUPABASE_KEY=your_key \
  -e SUPABASE_SERVICE_ROLE_KEY=your_service_key \
  personal-ai-assistant:latest
```

**With volumes (for local development):**
```bash
docker run -d \
  -p 5001:5001 \
  -v ollama-data:/root/.ollama \
  -v $(pwd)/resources:/app/resources \
  -e PINECONE_API_KEY=your_key \
  -e PINECONE_INDEX_NAME=your_index \
  -e SUPABASE_URL=your_url \
  -e SUPABASE_KEY=your_key \
  -e SUPABASE_SERVICE_ROLE_KEY=your_service_key \
  personal-ai-assistant:latest
```

**With .env file:**
```bash
docker run -d \
  -p 5001:5001 \
  --env-file backend/.env \
  personal-ai-assistant:latest
```

## Environment Variables

### Required (must be provided at runtime)

- `PINECONE_API_KEY` - Your Pinecone API key
- `PINECONE_INDEX_NAME` - Your Pinecone index name
- `SUPABASE_URL` - Your Supabase project URL
- `SUPABASE_KEY` - Your Supabase anon key
- `SUPABASE_SERVICE_ROLE_KEY` - Your Supabase service role key

### Optional (have defaults)

- `PORT` - Server port (default: `5001`)
- `ENVIRONMENT` - Environment mode (default: `production`)
- `OLLAMA_BASE_URL` - Ollama server URL (default: `http://localhost:11434`)
- `OLLAMA_MODEL` - LLM model name (default: `qwen2.5:0.5b`)
- `OLLAMA_EMBEDDING_MODEL` - Embedding model (default: `nomic-embed-text`)
- `TAVILY_API_KEY` - For web search (optional)
- `CORS_ORIGINS_STR` - CORS origins (comma-separated)
- `AUTH_REDIRECT_URL` - Auth callback URL

## Build Arguments

- `OLLAMA_MODEL` - Model to pre-download during build (default: `qwen2.5:0.5b`)

Example:
```bash
docker build --build-arg OLLAMA_MODEL=llama3.2:1b -t personal-ai-assistant:latest .
```

## Deployment Platforms

### Render

1. Connect your repository
2. Set build command: (leave empty - uses Dockerfile)
3. Set start command: (leave empty - uses CMD from Dockerfile)
4. Add environment variables in dashboard:
   - `PINECONE_API_KEY`
   - `PINECONE_INDEX_NAME`
   - `SUPABASE_URL`
   - `SUPABASE_KEY`
   - `SUPABASE_SERVICE_ROLE_KEY`
   - `PORT` (Render sets this automatically)
   - `OLLAMA_MODEL` (optional, defaults to `qwen2.5:0.5b`)

### AWS ECS / Fargate

```json
{
  "containerDefinitions": [{
    "name": "personal-ai-assistant",
    "image": "your-account.dkr.ecr.region.amazonaws.com/personal-ai-assistant:latest",
    "portMappings": [{
      "containerPort": 5001
    }],
    "environment": [
      {"name": "PINECONE_API_KEY", "value": "your_key"},
      {"name": "PINECONE_INDEX_NAME", "value": "your_index"},
      {"name": "SUPABASE_URL", "value": "your_url"},
      {"name": "SUPABASE_KEY", "value": "your_key"},
      {"name": "SUPABASE_SERVICE_ROLE_KEY", "value": "your_service_key"}
    ]
  }]
}
```

### Google Cloud Run

```bash
gcloud run deploy personal-ai-assistant \
  --image gcr.io/PROJECT_ID/personal-ai-assistant:latest \
  --platform managed \
  --region us-central1 \
  --port 5001 \
  --set-env-vars PINECONE_API_KEY=your_key,PINECONE_INDEX_NAME=your_index,SUPABASE_URL=your_url
```

### Docker Compose

```yaml
services:
  app:
    build: .
    ports:
      - "5001:5001"
    environment:
      - PINECONE_API_KEY=${PINECONE_API_KEY}
      - PINECONE_INDEX_NAME=${PINECONE_INDEX_NAME}
      - SUPABASE_URL=${SUPABASE_URL}
      - SUPABASE_KEY=${SUPABASE_KEY}
      - SUPABASE_SERVICE_ROLE_KEY=${SUPABASE_SERVICE_ROLE_KEY}
    volumes:
      - ollama-data:/root/.ollama
      - ./resources:/app/resources
```

## What the Dockerfile Does

1. **Builds frontend** (Node.js stage)
   - Installs dependencies
   - Builds React app to `dist/`

2. **Sets up backend** (Python stage)
   - Installs system dependencies (curl, git)
   - Installs `uv` package manager
   - Installs Ollama
   - Pre-downloads Ollama models (optional, can download at runtime)
   - Copies backend code
   - Creates virtual environment with `uv`
   - Installs Python dependencies

3. **Starts application**
   - Runs `start_with_ollama.sh` script
   - Script starts Ollama server
   - Script pulls models if needed
   - Starts FastAPI application

## Volumes (Optional)

Volumes are optional but recommended for:
- **Ollama models**: `-v ollama-data:/root/.ollama` (persists models between restarts)
- **Resources**: `-v $(pwd)/resources:/app/resources` (for PDF uploads)

For cloud deployments, you may want to use cloud storage instead of volumes.

## Troubleshooting

### Models Not Downloading

Models will download automatically on first use if not pre-downloaded during build. This may take 2-5 minutes.

### Environment Variables Not Working

Ensure variables are set in your deployment platform's environment configuration, not just in `.env` files (which may not be available in cloud deployments).

### Port Issues

The container exposes port 5001. Your deployment platform should map this to an external port. Render automatically sets `PORT` environment variable.






