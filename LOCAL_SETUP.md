# Local Development Setup Guide

This guide will help you start the Personal AI Assistant project locally.

## Prerequisites

1. **Node.js** (v20 or higher) - [Install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating)
2. **Python** (v3.12 or higher)
3. **uv** (Python package manager) - Will be auto-installed if missing
4. **Ollama** (optional, for local LLM) - [Install Ollama](https://ollama.ai)

## Quick Start (Automated)

The easiest way to start everything:

```bash
# Make start script executable (first time only)
chmod +x start.sh

# Start both backend and frontend
./start.sh
```

This will:
- Install dependencies automatically
- Start backend on `http://localhost:5001`
- Start frontend on `http://localhost:5000`
- Create log files in `logs/` directory

To stop everything:
```bash
./stop.sh
```

## Manual Setup

### Step 1: Backend Setup

1. **Navigate to backend directory:**
   ```bash
   cd backend
   ```

2. **Create `.env` file:**
   ```bash
   # Create .env file (copy from example if exists, or create new)
   touch .env
   ```

3. **Add required environment variables to `backend/.env`:**
   ```env
   # Required: Pinecone (Vector Database)
   PINECONE_API_KEY=your_pinecone_api_key
   PINECONE_INDEX_NAME=rag-oss
   
   # Required: Supabase (Database & Auth)
   SUPABASE_URL=https://your-project.supabase.co
   SUPABASE_KEY=your_supabase_anon_key
   SUPABASE_SERVICE_ROLE_KEY=your_service_role_key
   
   # Optional: Tavily (Web Search)
   TAVILY_API_KEY=your_tavily_api_key
   
   # Optional: Ollama (Local LLM)
   OLLAMA_BASE_URL=http://localhost:11434
   OLLAMA_MODEL=qwen2.5:0.5b
   OLLAMA_EMBEDDING_MODEL=nomic-embed-text
   
   # Optional: API Base URL (for frontend)
   API_BASE_URL=http://localhost:5001
   
   # Environment
   ENVIRONMENT=development
   PORT=5001
   ```

4. **Install dependencies and start backend:**
   ```bash
   # Install uv if not installed
   curl -LsSf https://astral.sh/uv/install.sh | sh
   export PATH="$HOME/.cargo/bin:$PATH"
   
   # Install Python dependencies
   uv sync
   
   # Start backend
   uv run python main.py
   # OR
   .venv/bin/python main.py
   ```

   Backend will be available at: `http://localhost:5001`

### Step 2: Frontend Setup

1. **Navigate to project root:**
   ```bash
   cd ..  # if you're in backend directory
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Start frontend dev server:**
   ```bash
   npm run dev
   ```

   Frontend will be available at: `http://localhost:5000` (or check terminal output)

## Getting API Keys

### Pinecone (Required)
1. Go to https://www.pinecone.io
2. Sign up for free account
3. Create a new index (name: `rag-oss`, dimensions: `384`)
4. Copy your API key

### Supabase (Required)
1. Go to https://supabase.com
2. Create a new project
3. Go to Settings → API
4. Copy your `URL` and `anon key`
5. Copy your `service_role key` (from same page)
6. Run the SQL schema from `backend/database_schema.sql` in Supabase SQL Editor

### Tavily (Optional - for web search)
1. Go to https://tavily.com
2. Sign up for free account
3. Get your API key from dashboard

### Ollama (Optional - for local LLM)
1. Install from https://ollama.ai
2. Start Ollama: `ollama serve`
3. Pull models:
   ```bash
   ollama pull qwen2.5:0.5b
   ollama pull nomic-embed-text
   ```

## Project Structure

```
personal-ai-assistant/
├── backend/              # Python FastAPI backend
│   ├── app/
│   │   ├── main.py      # Main FastAPI app
│   │   ├── config.py    # Configuration
│   │   └── ...
│   ├── .env             # Backend environment variables (create this)
│   └── ...
├── src/                  # React frontend
│   ├── components/
│   ├── pages/
│   └── ...
├── start.sh              # Start script (backend + frontend)
├── stop.sh               # Stop script
└── logs/                 # Log files (created automatically)
```

## Troubleshooting

### Backend won't start
- Check that `.env` file exists in `backend/` directory
- Verify all required environment variables are set
- Check `logs/backend.log` for errors
- Make sure port 5001 is not in use

### Frontend won't start
- Make sure Node.js is installed: `node --version`
- Try deleting `node_modules` and running `npm install` again
- Check `logs/frontend.log` for errors
- Make sure port 5000 is not in use

### API calls failing
- Make sure backend is running on port 5001
- Check browser console for CORS errors
- Verify `API_BASE_URL` in backend `.env` matches your setup
- Frontend will auto-fetch config from `/api/config` endpoint

### Ollama not working
- Make sure Ollama is running: `ollama serve`
- Check `OLLAMA_BASE_URL` in `.env` matches Ollama URL
- Pull required models: `ollama pull qwen2.5:0.5b`

## Development Tips

1. **View logs:**
   ```bash
   # Backend logs
   tail -f logs/backend.log
   
   # Frontend logs
   tail -f logs/frontend.log
   ```

2. **Stop all services:**
   ```bash
   ./stop.sh
   ```

3. **Restart everything:**
   ```bash
   ./stop.sh
   ./start.sh
   ```

4. **Backend only:**
   ```bash
   cd backend
   uv run python main.py
   ```

5. **Frontend only:**
   ```bash
   npm run dev
   ```

## Next Steps

- Read `backend/ENV_SETUP.md` for detailed environment variable setup
- Read `backend/SIMPLE_SETUP.md` for Supabase setup
- Read `OLLAMA_SETUP.md` for Ollama configuration

