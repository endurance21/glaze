# Multi-stage Dockerfile for Personal AI Assistant
# Stage 1: Build frontend
FROM node:20-alpine AS frontend-builder

WORKDIR /app

# Copy package files
COPY package.json ./
COPY package-lock.json* ./
COPY vite.config.ts ./
COPY tsconfig*.json ./
COPY tailwind.config.ts ./
COPY postcss.config.js ./
COPY components.json ./

# Install dependencies (use npm ci if lock file exists, otherwise npm install)
RUN if [ -f package-lock.json ]; then \
        npm ci --prefer-offline --no-audit; \
    else \
        npm install --prefer-offline --no-audit; \
    fi

# Copy frontend source
COPY src ./src
COPY index.html ./
COPY public ./public

# Build frontend
RUN npm run build

# Clean up node_modules and npm cache to reduce size
RUN rm -rf node_modules \
    && npm cache clean --force \
    && rm -rf /root/.npm /tmp/*

# Stage 2: Python backend with Ollama
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies (minimal set)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    procps \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Install uv (minimal installation)
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

# Verify uv and clean up installer cache
RUN uv --version && rm -rf /tmp/* /var/tmp/*

# Install Ollama at runtime (commented out to save image size)
# Ollama will be installed by start_with_ollama.sh script at container startup
# RUN curl -fsSL https://ollama.com/install.sh | sh

# Pre-download Ollama models (commented out to save image size)
# Models will be downloaded at runtime by start_with_ollama.sh script
# This reduces image size significantly - models can be several GB
# ARG OLLAMA_MODEL=qwen2.5:0.5b
# RUN ollama serve & \
#     sleep 15 && \
#     (ollama pull nomic-embed-text || echo "Failed to pull nomic-embed-text") && \
#     (ollama pull ${OLLAMA_MODEL} || echo "Failed to pull ${OLLAMA_MODEL}") && \
#     pkill ollama || true && \
#     echo "✅ Models downloaded (or will download on first use)"

# Copy backend files
COPY backend/pyproject.toml backend/
COPY backend/uv.lock* backend/
COPY backend/app ./backend/app
COPY backend/main.py ./backend/
COPY backend/scripts ./backend/scripts
COPY backend/README.md backend/

# Copy only necessary backend directories
COPY backend/agents ./backend/agents
COPY backend/services ./backend/services
COPY backend/core ./backend/core

# Copy frontend build from previous stage
COPY --from=frontend-builder /app/dist ./dist

# Create resources directory
RUN mkdir -p resources

# Set working directory to backend
WORKDIR /app/backend

# Create virtual environment and install dependencies with uv
# Use uv's default .venv (recommended approach)
# Use --no-dev to skip dev dependencies and reduce size
RUN uv sync --frozen --no-dev || uv sync --no-dev

# Verify uvicorn is installed
RUN .venv/bin/python -c "import uvicorn; print('✅ uvicorn installed')" || (echo "❌ uvicorn not found after uv sync" && exit 1)

# Aggressively clean up to reduce image size
RUN find /app -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true \
    && find /app -type f -name "*.pyc" -delete 2>/dev/null || true \
    && find /app -type f -name "*.pyo" -delete 2>/dev/null || true \
    && find /app -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true \
    && find /app -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true \
    && find /app -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true \
    && rm -rf /root/.cache/uv /root/.cache/pip /root/.cache/hatchling /tmp/* /var/tmp/* 2>/dev/null || true \
    && rm -rf /app/backend/.venv/lib/python*/site-packages/*/tests 2>/dev/null || true \
    && rm -rf /app/backend/.venv/lib/python*/site-packages/*/test 2>/dev/null || true \
    && find /app/backend/.venv -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true \
    && find /app/backend/.venv -type f -name "*.pyc" -delete 2>/dev/null || true

# Set default environment variables (can be overridden at runtime)
ENV ENVIRONMENT=production
ENV OLLAMA_BASE_URL=http://localhost:11434
ENV OLLAMA_MODEL=qwen2.5:0.5b
ENV OLLAMA_EMBEDDING_MODEL=nomic-embed-text
ENV PORT=5001
ENV PYTHONPATH=/app/backend
ENV PATH="/app/backend/.venv/bin:$PATH"

# Expose ports
EXPOSE 5001

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:5001/health || exit 1

# Start script (handles Ollama setup and FastAPI startup)
COPY backend/scripts/start_with_ollama.sh /app/backend/scripts/
RUN chmod +x /app/backend/scripts/start_with_ollama.sh

# Default command - starts Ollama and FastAPI
# Environment variables should be provided at runtime via:
# - docker run -e VAR=value
# - docker-compose environment section
# - Platform environment variables (Render, etc.)
CMD ["/app/backend/scripts/start_with_ollama.sh"]

