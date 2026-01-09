# Running the Docker Container

## Quick Start

### Build the Image

```bash
docker build -t personal-ai-assistant:latest .
```

### Run Locally (Easiest - using your existing .env file) ⭐

If you have a `.env` file in `backend/.env` (which you probably do for local development):

```bash
# Default: maps container port 8000 to host port 8000
docker run --name personal-ai-assistant -p 8000:8000 --env-file backend/.env personal-ai-assistant:latest
```

**Port Mapping**: The format is `-p HOST_PORT:CONTAINER_PORT`
- **HOST_PORT (8000)**: The port on your local machine - **always 8000** (this is what you access from outside Docker)
- **CONTAINER_PORT (8000)**: The port the server runs on inside the container (defaults to 8000, or whatever `PORT` env var is set to)

**If your `.env` file has a different PORT** (e.g., `PORT=3000`), adjust the container port:
```bash
# If PORT=3000 in .env, map host 8000 to container 3000
docker run --name personal-ai-assistant -p 8000:3000 --env-file backend/.env personal-ai-assistant:latest
```

**Or read PORT from .env automatically** (bash/zsh):
```bash
# Reads PORT from .env and maps to host port 8000
PORT=$(grep -E '^PORT=' backend/.env | cut -d '=' -f2 || echo "8000")
docker run --name personal-ai-assistant -p 8000:${PORT} --env-file backend/.env personal-ai-assistant:latest
```

This automatically loads all your environment variables from `backend/.env`!

**Note**: Make sure `ENVIRONMENT=production` is set in your `.env` file for the container.

**Container Name**: The `--name personal-ai-assistant` flag gives your container a friendly name, making it easier to manage:
- Start: `docker start personal-ai-assistant`
- Stop: `docker stop personal-ai-assistant`
- Remove: `docker rm personal-ai-assistant`
- View logs: `docker logs personal-ai-assistant`

If a container with this name already exists, either:
- Remove the old one: `docker rm personal-ai-assistant` (or `docker rm -f personal-ai-assistant` if it's running)
- Use a different name: `docker run --name personal-ai-assistant-v2 ...`

### Run Locally (with explicit environment variables)

If you prefer to set variables manually:

If you have a `.env` file in `backend/.env`, you can use it directly:

```bash
# Maps container port 8000 to host port 8000 (default)
docker run --name personal-ai-assistant -p 8000:8000 --env-file backend/.env personal-ai-assistant:latest
```

Or if your `.env` is in the project root:

```bash
docker run --name personal-ai-assistant -p 8000:8000 --env-file .env personal-ai-assistant:latest
```

**Port Mapping Explained**:
- `-p 8000:8000` means: map **host port 8000** (your local machine) to **container port 8000** (inside Docker)
- The server inside the container uses the `PORT` environment variable (defaults to 8000)
- If `PORT=3000` in your `.env`, change the mapping to: `-p 8000:3000`
- **Always use 8000 as the host port** (first number) - this is what you'll access from your browser

**Note**: Make sure your `.env` file has all required variables (see Required Environment Variables section below).

## Required Environment Variables

The app **will not start** without these:

- `PINECONE_API_KEY` - Required (app crashes on startup without it)
- `SUPABASE_URL` - Required for database and auth
- `SUPABASE_KEY` - Required for database and auth
- `SUPABASE_SERVICE_ROLE_KEY` - Required for database operations

### LLM Provider Configuration

**Important**: The app defaults to using **Ollama**. To use **Azure OpenAI**, you must set:

- `LLM_PROVIDER=azure` - For Azure OpenAI (defaults to "ollama")

**If using Azure OpenAI** (`LLM_PROVIDER=azure`):
- `AZURE_OPENAI_API_KEY` - Required (your subscription key)
- `AZURE_OPENAI_ENDPOINT` - Required (e.g., `https://glaze.cognitiveservices.azure.com/`)
- `AZURE_OPENAI_DEPLOYMENT_NAME` - Required (your deployment name, e.g., `gpt-5-nano`)
- `AZURE_OPENAI_API_VERSION` - Optional (defaults to "2024-12-01-preview")
- `AZURE_OPENAI_MODEL_NAME` - Optional (your model name, e.g., `gpt-5-nano`)

**If using Ollama** (default, or `LLM_PROVIDER=ollama`):
- `OLLAMA_BASE_URL` - Optional (defaults to "http://localhost:11434")
- `OLLAMA_MODEL` - Optional (defaults to "qwen2.5:0.5b")
- `OLLAMA_EMBEDDING_MODEL` - Optional (defaults to "nomic-embed-text")

## Test the Container

After starting, test the health endpoint:

```bash
curl http://localhost:8000/health
```

Should return: `{"status":"healthy"}`

## Common Errors

### `pinecone_api_key Field required`

**Error**: The app is trying to start but `PINECONE_API_KEY` is not set.

**Fix**: Set the environment variable:
```bash
docker run --name personal-ai-assistant -e PINECONE_API_KEY=your-key ...
```

### `ValidationError` for other fields

**Error**: Other required fields are missing.

**Fix**: Set all required environment variables (see list above).

### Port already in use

**Error**: `Bind for 0.0.0.0:8000 failed: port is already allocated`

**Fix Options**:

1. **Use a different host port** (easiest):
   ```bash
   # Maps container port 8000 to host port 8080
   docker run --name personal-ai-assistant -p 8080:8000 --env-file backend/.env personal-ai-assistant:latest
   ```
   Then access at: `http://localhost:8080`
   
   **Note**: The format is `-p HOST_PORT:CONTAINER_PORT`. If your container uses a different PORT (e.g., 3000), adjust accordingly:
   ```bash
   docker run --name personal-ai-assistant -p 8080:3000 --env-file backend/.env personal-ai-assistant:latest
   ```

2. **Stop what's using port 8000**:
   ```bash
   # Find what's using the port
   lsof -i :8000
   
   # Kill the process (replace PID with actual process ID)
   kill -9 <PID>
   ```

3. **Stop all Docker containers**:
   ```bash
   docker ps
   docker stop <container-id>
   ```

## Production Deployment

For Azure Container Apps, set all environment variables in the Container App configuration (see `AZURE_CONTAINER_APPS.md`).

