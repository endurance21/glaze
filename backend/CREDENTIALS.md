# Required Credentials

To run the Glaze backend, you need the following credentials:

## 1. Pinecone (Required)

**What it's for:** Vector database for storing document embeddings

**How to get it:**
1. Go to https://www.pinecone.io
2. Sign up for a free account
3. Create a new project
4. Copy your API key from the dashboard
5. Note your environment (e.g., `us-east-1`, `us-west1-gcp`, `gcp-starter`)

**Environment Variables:**
- `PINECONE_API_KEY` - Your Pinecone API key
- `PINECONE_ENVIRONMENT` - Your Pinecone environment (e.g., `us-east-1`)
- `PINECONE_INDEX_NAME` - Name for your index (default: `glaze-rag`)

## 2. Tavily (Required)

**What it's for:** Web search API for finding relevant information online

**How to get it:**
1. Go to https://tavily.com
2. Sign up for a free account
3. Get your API key from the dashboard

**Environment Variable:**
- `TAVILY_API_KEY` - Your Tavily API key

## 3. Ollama (Required - Local)

**What it's for:** Local LLM inference using LLaMA models

**How to set it up:**
1. Install Ollama from https://ollama.ai
2. Pull the llama2 model:
   ```bash
   ollama pull llama2
   ```
3. Make sure Ollama is running (default: http://localhost:11434)

**No API key needed** - Ollama runs locally

## Setup Instructions

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and add your credentials:
   ```env
   PINECONE_API_KEY=your_pinecone_api_key
   PINECONE_ENVIRONMENT=us-east-1
   PINECONE_INDEX_NAME=glaze-rag
   TAVILY_API_KEY=your_tavily_api_key
   ```

3. Or export them in your shell:
   ```bash
   export PINECONE_API_KEY=your_key
   export PINECONE_ENVIRONMENT=us-east-1
   export PINECONE_INDEX_NAME=glaze-rag
   export TAVILY_API_KEY=your_key
   ```

## Testing Your Setup

After setting up credentials, test the backend:

```bash
cd backend
python main.py
```

The server should start on http://localhost:5001

Visit http://localhost:5001/ to see the API status.

