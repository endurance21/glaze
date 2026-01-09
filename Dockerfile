# Multi-stage Dockerfile for Azure Container Apps
# Stage 1: Build frontend
FROM node:20-alpine AS frontend-builder

WORKDIR /app

# Copy package files
COPY package.json package-lock.json* ./
COPY vite.config.ts tsconfig*.json tailwind.config.ts postcss.config.js components.json ./

# Install dependencies
RUN npm ci --prefer-offline --no-audit

# Copy frontend source
COPY src ./src
COPY index.html ./
COPY public ./public

# Build frontend (no API base URL needed - uses relative paths)
RUN npm run build

# Clean up
RUN rm -rf node_modules && npm cache clean --force

# Stage 2: Python backend
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv (fast Python package manager)
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:$PATH"

# Copy backend files (pyproject.toml, uv.lock, and README.md together)
COPY backend/pyproject.toml backend/uv.lock* backend/README.md ./
COPY backend/app ./app

# Copy frontend build from previous stage
# main.py expects: Path(__file__).parent.parent.parent / "dist"
# __file__ = /app/app/main.py, so parent.parent.parent = / (root)
# So we need dist at /dist, not /app/dist
COPY --from=frontend-builder /app/dist /dist

# Create resources directory for PDFs
# main.py expects: Path(__file__).parent.parent.parent / "resources"
# __file__ = /app/app/main.py, so parent.parent.parent = / (root)
# So resources should be at /resources
RUN mkdir -p /resources

# Install Python dependencies using uv
# Remove lock file if it exists to force fresh install from pyproject.toml
# This ensures all packages (including langchain-openai) are installed
RUN if [ -f "uv.lock" ]; then \
        echo "⚠️  uv.lock found - removing to ensure fresh install from pyproject.toml"; \
        rm uv.lock; \
    fi && \
    uv sync --no-dev

# Debug: List installed langchain packages
RUN .venv/bin/pip list | grep -i langchain || echo "No langchain packages found"

# Verify critical packages - install missing ones if needed
RUN .venv/bin/python -c "import langchain_ollama; import langchain_openai; import fastapi; print('✅ All packages installed')" || \
    (echo "❌ Package verification failed - installing missing packages..." && \
     .venv/bin/pip install --no-cache-dir langchain-openai>=1.0.0 && \
     .venv/bin/python -c "import langchain_ollama; import langchain_openai; import fastapi; print('✅ All packages installed after fix')" || \
     (echo "❌ Still missing packages. Installed langchain packages:" && \
      .venv/bin/pip list | grep -i langchain && \
      exit 1))

# Clean up Python cache
RUN find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true && \
    find . -type f -name "*.pyc" -delete 2>/dev/null || true

# Set environment variables (can be overridden in Azure Container Apps)
ENV ENVIRONMENT=production
ENV PORT=8000
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# Add uv's virtual environment to PATH
ENV PATH="/app/.venv/bin:$PATH"

# Expose port (Azure Container Apps will set PORT automatically)
EXPOSE 8000

# Health check (use default port 8000, Azure will override PORT env var)
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Start the application
# Azure Container Apps will set PORT automatically via environment variable
# The app reads PORT from environment (config.py uses Field(default=8000, env="PORT"))
# Use uv run to ensure we're using the correct Python environment
# JSON format recommended by Docker (use sh -c for variable expansion)
CMD ["sh", "-c", "uv run python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
