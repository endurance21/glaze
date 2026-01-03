#!/bin/bash
# Test deployment script - runs Ollama, backend, and frontend locally
# This simulates the Render deployment environment

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
OLLAMA_PORT=11434
BACKEND_PORT=5001
FRONTEND_PORT=5000
OLLAMA_URL="http://localhost:${OLLAMA_PORT}"
BACKEND_URL="http://localhost:${BACKEND_PORT}"
FRONTEND_URL="http://localhost:${FRONTEND_PORT}"

# UV command (will be set during setup)
UV_CMD=""

# Cleanup function
cleanup() {
    echo -e "\n${YELLOW}🛑 Shutting down services...${NC}"
    
    # Kill processes
    if [ ! -z "$OLLAMA_PID" ]; then
        kill $OLLAMA_PID 2>/dev/null || true
        echo "✅ Stopped Ollama"
    fi
    
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null || true
        echo "✅ Stopped Backend"
    fi
    
    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null || true
        echo "✅ Stopped Frontend"
    fi
    
    echo -e "${GREEN}✅ All services stopped${NC}"
    exit 0
}

# Trap Ctrl+C
trap cleanup SIGINT SIGTERM

echo -e "${BLUE}🚀 Starting Deployment Test${NC}"
echo "================================"

# Step 1: Check/Install Ollama
echo -e "\n${BLUE}Step 1: Setting up Ollama...${NC}"
if ! command -v ollama &> /dev/null; then
    echo -e "${YELLOW}📥 Ollama not found. Installing...${NC}"
    curl -fsSL https://ollama.com/install.sh | sh || {
        echo -e "${RED}❌ Failed to install Ollama${NC}"
        echo "Please install Ollama manually from https://ollama.ai"
        exit 1
    }
    echo -e "${GREEN}✅ Ollama installed${NC}"
else
    echo -e "${GREEN}✅ Ollama already installed${NC}"
fi

# Step 2: Start Ollama
echo -e "\n${BLUE}Step 2: Starting Ollama service...${NC}"
if pgrep -x "ollama" > /dev/null; then
    echo -e "${YELLOW}⚠️  Ollama is already running${NC}"
else
    echo "Starting Ollama on port ${OLLAMA_PORT}..."
    ollama serve > /tmp/ollama_test.log 2>&1 &
    OLLAMA_PID=$!
    echo "Ollama PID: $OLLAMA_PID"
    
    # Wait for Ollama to be ready
    echo "⏳ Waiting for Ollama to start..."
    MAX_WAIT=30
    for i in $(seq 1 $MAX_WAIT); do
        if curl -s ${OLLAMA_URL}/api/tags > /dev/null 2>&1; then
            echo -e "${GREEN}✅ Ollama is running${NC}"
            break
        fi
        if [ $i -eq $MAX_WAIT ]; then
            echo -e "${RED}❌ Ollama failed to start after ${MAX_WAIT} seconds${NC}"
            echo "Logs:"
            tail -20 /tmp/ollama_test.log
            exit 1
        fi
        sleep 1
    done
fi

# Step 3: Pull required models
echo -e "\n${BLUE}Step 3: Checking for required models...${NC}"
MODELS=("nomic-embed-text" "llama3.1")

for model in "${MODELS[@]}"; do
    if ollama list 2>/dev/null | grep -q "$model"; then
        echo -e "${GREEN}✅ $model already available${NC}"
    else
        echo -e "${YELLOW}📥 Pulling $model (this may take several minutes)...${NC}"
        ollama pull "$model" || {
            echo -e "${RED}❌ Failed to pull $model${NC}"
            echo "You can continue, but the model will download on first use"
        }
        echo -e "${GREEN}✅ $model downloaded${NC}"
    fi
done

# Step 4: Check and install uv
echo -e "\n${BLUE}Step 4: Checking uv (Python package manager)...${NC}"
if ! command -v uv &> /dev/null; then
    echo -e "${YELLOW}⚠️  uv not found. Installing uv...${NC}"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
    # Try to source shell config to get uv in PATH
    if [ -f "$HOME/.zshrc" ]; then
        source "$HOME/.zshrc" 2>/dev/null || true
    fi
    if [ -f "$HOME/.bashrc" ]; then
        source "$HOME/.bashrc" 2>/dev/null || true
    fi
    # Verify uv is now available
    if ! command -v uv &> /dev/null; then
        echo -e "${YELLOW}⚠️  uv installation may require shell restart. Trying direct path...${NC}"
        export PATH="$HOME/.cargo/bin:$PATH"
        if [ -f "$HOME/.cargo/bin/uv" ]; then
            UV_CMD="$HOME/.cargo/bin/uv"
        else
            echo -e "${RED}❌ Could not find uv. Please install manually: curl -LsSf https://astral.sh/uv/install.sh | sh${NC}"
            exit 1
        fi
    else
        UV_CMD="uv"
    fi
else
    UV_CMD="uv"
    echo -e "${GREEN}✅ uv already installed${NC}"
fi

# Verify uv works
if ! $UV_CMD --version &> /dev/null; then
    echo -e "${RED}❌ uv is not working properly${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Using uv: $($UV_CMD --version)${NC}"

# Step 5: Setup Python environment with uv
echo -e "\n${BLUE}Step 5: Setting up Python environment with uv...${NC}"
cd backend

# Check if virtual environment exists or create with uv
if [ ! -d "venv" ]; then
    echo -e "${BLUE}📦 Creating virtual environment with uv...${NC}"
    $UV_CMD venv venv
    echo -e "${GREEN}✅ Virtual environment created${NC}"
else
    echo -e "${GREEN}✅ Virtual environment already exists${NC}"
fi

# Install dependencies using uv sync (from pyproject.toml)
echo -e "${BLUE}📥 Installing backend dependencies with uv sync...${NC}"
if [ -f "uv.lock" ]; then
    $UV_CMD sync --frozen || {
        echo -e "${YELLOW}⚠️  Frozen sync failed, trying without frozen...${NC}"
        $UV_CMD sync
    }
else
    $UV_CMD sync || {
        echo -e "${RED}❌ Failed to sync dependencies with uv${NC}"
        cd ..
        exit 1
    }
fi
echo -e "${GREEN}✅ Python dependencies installed with uv${NC}"

cd ..

# Step 6: Check Node environment
echo -e "\n${BLUE}Step 6: Checking Node environment...${NC}"
if ! command -v node &> /dev/null; then
    echo -e "${RED}❌ Node.js not found. Please install Node.js 20.x${NC}"
    exit 1
fi

NODE_VERSION=$(node -v | cut -d'v' -f2 | cut -d'.' -f1)
if [ "$NODE_VERSION" -lt 18 ]; then
    echo -e "${YELLOW}⚠️  Node.js version is less than 18. Recommended: Node.js 20.x${NC}"
fi

# Install Node dependencies
if [ ! -d "node_modules" ]; then
    echo "Installing Node dependencies..."
    npm install
    echo -e "${GREEN}✅ Node dependencies installed${NC}"
else
    echo -e "${GREEN}✅ Node dependencies already installed${NC}"
fi

# Step 7: Set environment variables
echo -e "\n${BLUE}Step 7: Setting environment variables...${NC}"
export ENVIRONMENT=production
export OLLAMA_BASE_URL=${OLLAMA_URL}
export PORT=${BACKEND_PORT}
export VITE_API_BASE_URL=${BACKEND_URL}

# Check for required environment variables
if [ -z "$PINECONE_API_KEY" ]; then
    echo -e "${YELLOW}⚠️  PINECONE_API_KEY not set (required for vector store)${NC}"
fi

if [ -z "$SUPABASE_URL" ]; then
    echo -e "${YELLOW}⚠️  SUPABASE_URL not set (required for database)${NC}"
fi

# Step 8: Start Backend
echo -e "\n${BLUE}Step 8: Starting Backend (FastAPI) with uv...${NC}"
cd backend

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}⚠️  .env file not found in backend/. Creating from .env.example...${NC}"
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo -e "${YELLOW}⚠️  Please update backend/.env with your credentials!${NC}"
    else
        echo -e "${YELLOW}⚠️  .env.example not found. Please create backend/.env manually.${NC}"
    fi
fi

# Start backend with uv run
echo "Starting backend with: $UV_CMD run python -m uvicorn app.main:app --host 0.0.0.0 --port ${BACKEND_PORT}"
$UV_CMD run python -m uvicorn app.main:app --host 0.0.0.0 --port ${BACKEND_PORT} > /tmp/backend_test.log 2>&1 &
BACKEND_PID=$!
cd ..
echo "Backend PID: $BACKEND_PID"

# Wait for backend to be ready
echo "⏳ Waiting for backend to start..."
MAX_WAIT=30
for i in $(seq 1 $MAX_WAIT); do
    if curl -s ${BACKEND_URL}/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Backend is running at ${BACKEND_URL}${NC}"
        break
    fi
    if [ $i -eq $MAX_WAIT ]; then
        echo -e "${RED}❌ Backend failed to start after ${MAX_WAIT} seconds${NC}"
        echo "Logs:"
        tail -20 /tmp/backend_test.log
        cleanup
        exit 1
    fi
    sleep 1
done

# Step 9: Start Frontend
echo -e "\n${BLUE}Step 9: Starting Frontend (Vite)...${NC}"
npm run dev > /tmp/frontend_test.log 2>&1 &
FRONTEND_PID=$!
echo "Frontend PID: $FRONTEND_PID"

# Wait for frontend to be ready
echo "⏳ Waiting for frontend to start..."
MAX_WAIT=30
for i in $(seq 1 $MAX_WAIT); do
    if curl -s ${FRONTEND_URL} > /dev/null 2>&1; then
        echo -e "${GREEN}✅ Frontend is running at ${FRONTEND_URL}${NC}"
        break
    fi
    if [ $i -eq $MAX_WAIT ]; then
        echo -e "${YELLOW}⚠️  Frontend may still be starting...${NC}"
        break
    fi
    sleep 1
done

# Step 10: Test endpoints
echo -e "\n${BLUE}Step 10: Testing endpoints...${NC}"

# Test Ollama
echo -n "Testing Ollama... "
if curl -s ${OLLAMA_URL}/api/tags > /dev/null 2>&1; then
    echo -e "${GREEN}✅${NC}"
else
    echo -e "${RED}❌${NC}"
fi

# Test Backend
echo -n "Testing Backend health... "
if curl -s ${BACKEND_URL}/health | grep -q "healthy"; then
    echo -e "${GREEN}✅${NC}"
else
    echo -e "${RED}❌${NC}"
fi

# Test Frontend
echo -n "Testing Frontend... "
if curl -s ${FRONTEND_URL} > /dev/null 2>&1; then
    echo -e "${GREEN}✅${NC}"
else
    echo -e "${YELLOW}⚠️${NC}"
fi

# Summary
echo -e "\n${GREEN}================================${NC}"
echo -e "${GREEN}✅ Deployment Test Complete!${NC}"
echo -e "${GREEN}================================${NC}"
echo ""
echo -e "${BLUE}Services running:${NC}"
echo "  • Ollama:     ${OLLAMA_URL}"
echo "  • Backend:    ${BACKEND_URL}"
echo "  • Frontend:   ${FRONTEND_URL}"
echo ""
echo -e "${BLUE}Test URLs:${NC}"
echo "  • Frontend:   ${FRONTEND_URL}"
echo "  • Backend API: ${BACKEND_URL}/docs"
echo "  • Health:    ${BACKEND_URL}/health"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop all services${NC}"
echo ""

# Keep script running
wait

