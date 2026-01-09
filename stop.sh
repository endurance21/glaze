#!/bin/bash

# Stop script for Glaze - Backend and Frontend

set -e

# Colors for output
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

echo -e "${YELLOW}🛑 Stopping Glaze Application...${NC}\n"

# Check if .pids file exists
if [ ! -f ".pids" ]; then
    echo -e "${YELLOW}⚠️  No .pids file found. Trying to find and kill processes manually...${NC}"
    
    # Try to find and kill backend (Python process with main.py)
    BACKEND_PIDS=$(ps aux | grep "[p]ython.*main.py" | awk '{print $2}')
    if [ ! -z "$BACKEND_PIDS" ]; then
        echo -e "${RED}🔪 Killing backend processes...${NC}"
        echo $BACKEND_PIDS | xargs kill -9 2>/dev/null || true
    fi
    
    # Try to find and kill frontend (Vite process)
    FRONTEND_PIDS=$(ps aux | grep "[n]ode.*vite" | awk '{print $2}')
    if [ ! -z "$FRONTEND_PIDS" ]; then
        echo -e "${RED}🔪 Killing frontend processes...${NC}"
        echo $FRONTEND_PIDS | xargs kill -9 2>/dev/null || true
    fi
    
    # Also try to kill by port
    echo -e "${YELLOW}🔍 Checking for processes on ports 5001 and 5000...${NC}"
    
    # Kill process on port 5001 (backend)
    if lsof -ti:5001 > /dev/null 2>&1; then
        echo -e "${RED}🔪 Killing process on port 5001...${NC}"
        lsof -ti:5001 | xargs kill -9 2>/dev/null || true
    fi
    
    # Kill process on port 5000 (frontend)
    if lsof -ti:5000 > /dev/null 2>&1; then
        echo -e "${RED}🔪 Killing process on port 5000...${NC}"
        lsof -ti:5000 | xargs kill -9 2>/dev/null || true
    fi
    
    echo -e "${GREEN}✅ Cleanup complete${NC}"
    exit 0
fi

# Read PIDs from file
PIDS=$(cat .pids)

if [ -z "$PIDS" ]; then
    echo -e "${YELLOW}⚠️  .pids file is empty${NC}"
    rm -f .pids
    exit 0
fi

# Kill all processes
echo -e "${RED}🔪 Stopping processes...${NC}"
for PID in $PIDS; do
    if kill -0 $PID 2>/dev/null; then
        echo -e "   Stopping PID: $PID"
        kill $PID 2>/dev/null || true
    fi
done

# Wait a bit for graceful shutdown
sleep 2

# Force kill if still running
for PID in $PIDS; do
    if kill -0 $PID 2>/dev/null; then
        echo -e "   Force killing PID: $PID"
        kill -9 $PID 2>/dev/null || true
    fi
done

# Clean up .pids file
rm -f .pids

# Also check for any remaining processes on ports
if lsof -ti:5001 > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  Process still running on port 5001, killing...${NC}"
    lsof -ti:5001 | xargs kill -9 2>/dev/null || true
fi

if lsof -ti:5000 > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  Process still running on port 5000, killing...${NC}"
    lsof -ti:5000 | xargs kill -9 2>/dev/null || true
fi

echo -e "\n${GREEN}✅ All services stopped${NC}\n"

