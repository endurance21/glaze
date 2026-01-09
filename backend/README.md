# Glaze AI Backend

Clean, production-ready backend for AI-powered RAG (Retrieval-Augmented Generation) with Pinecone vector store.

## Features

- ✅ **PDF Upload & Processing**: Upload PDFs, automatically chunk and embed
- ✅ **Pinecone Integration**: Works with Pinecone 8.0.0+ (serverless)
- ✅ **FastAPI**: Modern async API with automatic docs
- ✅ **Clean Architecture**: Modular, maintainable codebase

## Setup

### 1. Install Dependencies

```bash
cd backend
uv sync
```

### 2. Configure Environment

Create a `.env` file:

```env
# Pinecone
PINECONE_API_KEY=your_api_key
PINECONE_INDEX_NAME=rag-oss
PINECONE_NAMESPACE=rag-pdf
PINECONE_HOST=https://your-index-host.pinecone.io

# Ollama (for embeddings)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_EMBEDDING_MODEL=nomic-embed-text

# Server
PORT=5001
HOST=0.0.0.0
```

### 3. Start Ollama (if using local embeddings)

```bash
# Make sure Ollama is running with your embedding model
ollama pull nomic-embed-text
```

### 4. Run the Backend

```bash
uv run python main.py
```

Or use the start script from project root:
```bash
./start.sh
```

## API Endpoints

### Upload PDF
```bash
POST /upload
Content-Type: multipart/form-data

# Upload a PDF file
curl -X POST http://localhost:5001/upload \
  -F "file=@document.pdf"
```

### Search
```bash
POST /search?query=your_search_query&k=5

curl -X POST "http://localhost:5001/search?query=what%20is%20AI&k=5"
```

### Health Check
```bash
GET /health
```

## Architecture

```
backend/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration (Pydantic settings)
│   ├── services/
│   │   ├── pinecone_store.py    # Pinecone vector store service
│   │   └── pdf_processor.py     # PDF processing (chunk, embed)
│   └── core/
│       └── logger.py         # Logging setup
├── main.py                  # Entry point
└── pyproject.toml          # Dependencies (uv)
```

## Tech Stack

- **FastAPI**: Web framework
- **Pinecone**: Vector database (v8.0.0+)
- **LangChain**: Document processing and embeddings
- **Ollama**: Local LLM for embeddings
- **uv**: Fast Python package manager

## Development

All dependencies managed with `uv` - no pip needed!

```bash
# Install dependencies
uv sync

# Run with auto-reload
uv run python main.py

# Add new dependency
uv add package-name
```
