#!/bin/bash

# Start script for Glaze - Backend and Frontend together

set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 Starting Glaze Application...${NC}\n"

# Check if processes are already running
if [ -f ".pids" ]; then
    echo -e "${YELLOW}⚠️  Found existing .pids file. Run ./stop.sh first or remove .pids file.${NC}"
    exit 1
fi

# Create pids file
touch .pids

# Function to cleanup on exit
cleanup() {
    echo -e "\n${YELLOW}🛑 Shutting down...${NC}"
    ./stop.sh
    exit 0
}

# Trap Ctrl+C
trap cleanup SIGINT SIGTERM

# Start Backend
echo -e "${BLUE}📦 Starting Backend...${NC}"
cd backend

# Check if uv is installed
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
            alias uv="$HOME/.cargo/bin/uv"
        else
            echo -e "${YELLOW}❌ Could not find uv. Please install manually: curl -LsSf https://astral.sh/uv/install.sh | sh${NC}"
            exit 1
        fi
    fi
fi

# Check if virtual environment exists or create with uv
if [ ! -d "venv" ]; then
    echo -e "${BLUE}📦 Creating virtual environment with uv...${NC}"
    uv venv venv
fi

# Activate virtual environment first
# source venv/bin/activate

# Install dependencies using uv sync (pyproject.toml)
# Use --no-install-project to skip building the package itself
# Use --active to sync to the currently active venv
echo -e "${BLUE}📥 Installing backend dependencies with uv sync...${NC}"
# Use uv directly if available, otherwise use the alias
if command -v uv &> /dev/null; then
    uv sync --frozen
elif [ -f "$HOME/.cargo/bin/uv" ]; then
    "$HOME/.cargo/bin/uv" sync --no-install-project --active
else
    echo -e "${YELLOW}❌ uv not found. Please install uv first.${NC}"
    exit 1
fi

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

# Start backend in background
echo -e "${GREEN}✅ Starting backend server on http://localhost:5001${NC}"
uv run python main.py > ../logs/backend.log 2>&1 &
BACKEND_PID=$!
echo $BACKEND_PID >> ../.pids
cd ..

# Wait a bit for backend to start
sleep 3

# Check if backend is running
if ! kill -0 $BACKEND_PID 2>/dev/null; then
    echo -e "${YELLOW}❌ Backend failed to start. Check logs/backend.log${NC}"
    rm -f .pids
    exit 1
fi

# Start Frontend
echo -e "${BLUE}🎨 Starting Frontend...${NC}"

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo -e "${BLUE}📥 Installing frontend dependencies...${NC}"
    npm install
fi

# Start frontend in background
echo -e "${GREEN}✅ Starting frontend server${NC}"
npm run dev > logs/frontend.log 2>&1 &
FRONTEND_PID=$!
echo $FRONTEND_PID >> .pids

# Wait a bit for frontend to start
sleep 3

# Check if frontend is running
if ! kill -0 $FRONTEND_PID 2>/dev/null; then
    echo -e "${YELLOW}❌ Frontend failed to start. Check logs/frontend.log${NC}"
    rm -f .pids
    exit 1
fi

# Create logs directory if it doesn't exist
mkdir -p logs

echo -e "\n${GREEN}✨ Glaze is running!${NC}\n"
echo -e "${BLUE}📊 Services:${NC}"
echo -e "   Backend:  http://localhost:5001"
echo -e "   Frontend: http://localhost:5000 (or check terminal output)"
echo -e "\n${BLUE}📝 Logs:${NC}"
echo -e "   Backend:  logs/backend.log"
echo -e "   Frontend: logs/frontend.log"
echo -e "\n${YELLOW}💡 Press Ctrl+C to stop all services${NC}\n"

# Wait for processes
wait

