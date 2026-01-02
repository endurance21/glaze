# Environment Variables Setup

## Quick Start

1. **Create `.env` file in the `backend/` directory**:
   ```bash
   cd backend
   cp .env.example .env
   ```

2. **Edit `.env` file** with your actual credentials:
   ```bash
   # Use your preferred editor
   nano .env
   # or
   vim .env
   # or
   code .env
   ```

3. **Add your credentials**:
   ```env
   PINECONE_API_KEY=your_actual_pinecone_key
   PINECONE_ENVIRONMENT=us-east-1
   TAVILY_API_KEY=your_actual_tavily_key
   ```

## File Location

The `.env` file should be located at:
```
backend/.env
```

**Important**: The `.env` file is in `.gitignore` and will NOT be committed to git.

## Required Variables

You MUST set these variables:

```env
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_ENVIRONMENT=us-east-1  # or your Pinecone environment
TAVILY_API_KEY=your_tavily_api_key
```

## Optional Variables

All other variables have sensible defaults. You can override them if needed:

```env
# Ollama (if not using defaults)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama2

# RAG settings
CHUNK_SIZE=1000
TOP_K_RETRIEVAL=4

# Server settings
PORT=5001
LOG_LEVEL=INFO
```

## Alternative: Export in Shell

Instead of using `.env` file, you can export variables in your shell:

```bash
export PINECONE_API_KEY=your_key
export PINECONE_ENVIRONMENT=us-east-1
export TAVILY_API_KEY=your_key
```

Then run:
```bash
python main.py
```

## Verification

To verify your environment variables are loaded:

```python
from config import settings
print(settings.pinecone_api_key)  # Should show your key (be careful!)
```

## Production

For production, use:
- Environment variables set in your deployment platform
- Secrets management (AWS Secrets Manager, HashiCorp Vault, etc.)
- Never commit `.env` files to version control

