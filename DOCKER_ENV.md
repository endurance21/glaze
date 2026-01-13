# Docker Environment Variables

## Overview

The Docker setup supports multiple ways to provide environment variables:

1. **External environment variables** (recommended for production)
2. **`.env` files** (convenient for local development)
3. **Direct `environment:` section** in `docker-compose.yml`

## Priority Order

Environment variables are loaded in this order (later values override earlier ones):

1. System environment variables
2. `.env` files (if they exist)
3. `environment:` section in docker-compose.yml

## Using External Environment Variables

### Option 1: Export in Shell

```bash
export PINECONE_API_KEY=your_key
export PINECONE_INDEX_NAME=your_index
export SUPABASE_URL=your_url
export SUPABASE_KEY=your_key
export SUPABASE_SERVICE_ROLE_KEY=your_service_key

docker-compose up
```

### Option 2: Pass via Command Line

```bash
PINECONE_API_KEY=your_key \
PINECONE_INDEX_NAME=your_index \
SUPABASE_URL=your_url \
docker-compose up
```

### Option 3: Use .env Files (Optional)

Create `.env` files in the project root or `backend/` directory:

```bash
# backend/.env or .env
PINECONE_API_KEY=your_key
PINECONE_INDEX_NAME=your_index
SUPABASE_URL=your_url
SUPABASE_KEY=your_key
SUPABASE_SERVICE_ROLE_KEY=your_service_key
```

**Note**: `.env` files are optional. If they don't exist, Docker Compose will gracefully skip them and use external environment variables instead.

## Required Variables

These must be provided via one of the methods above:

- `PINECONE_API_KEY` - Your Pinecone API key
- `PINECONE_INDEX_NAME` - Your Pinecone index name
- `SUPABASE_URL` - Your Supabase project URL
- `SUPABASE_KEY` - Your Supabase anon key
- `SUPABASE_SERVICE_ROLE_KEY` - Your Supabase service role key

## Optional Variables

These have defaults but can be overridden:

- `TAVILY_API_KEY` - For web search (optional)
- `OLLAMA_BASE_URL` - Default: `http://localhost:11434`
- `OLLAMA_EMBEDDING_MODEL` - Default: `nomic-embed-text`
- `OLLAMA_MODEL` - Default: `llama3.1`
- `PORT` - Default: `5001`
- `ENVIRONMENT` - Default: `development`
- `CORS_ORIGINS_STR` - CORS origins (comma-separated or JSON array)
- `AUTH_REDIRECT_URL` - Default: `http://localhost:5000/auth/callback`

## Production Deployment

For production (e.g., Render, AWS, etc.):

1. **Do NOT commit `.env` files** to version control
2. Set environment variables in your deployment platform's dashboard
3. The application will automatically use those variables

### Example: Render

In Render dashboard, go to your service → Environment → Add Environment Variable:

```
PINECONE_API_KEY=your_key
PINECONE_INDEX_NAME=your_index
SUPABASE_URL=your_url
...
```

## Verification

To verify environment variables are loaded correctly:

```bash
# Check what Docker Compose sees
docker-compose config

# Check inside the container
docker-compose exec app env | grep PINECONE
```

## Troubleshooting

### Missing Variables Error

If you see errors about missing required variables:

1. Check that variables are set: `echo $PINECONE_API_KEY`
2. Verify Docker Compose sees them: `docker-compose config`
3. Check container logs: `docker-compose logs app`

### .env File Not Found

This is **not an error**. Docker Compose will skip missing `.env` files and use external environment variables instead. This is the expected behavior for production deployments.






