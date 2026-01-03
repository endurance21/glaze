#!/bin/bash
# Build Docker image for Personal AI Assistant

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${BLUE}🐳 Building Docker image...${NC}"

# Build the image
docker build -t personal-ai-assistant:latest .

echo -e "${GREEN}✅ Docker image built successfully!${NC}"
echo ""
echo -e "${BLUE}Useful commands:${NC}"
echo "  Run:         ./docker-run.sh"
echo "  Stop:        ./docker-stop.sh"
echo "  Restart:     ./docker-stop.sh && ./docker-run.sh"
echo ""
echo -e "${BLUE}Or manually:${NC}"
echo "  docker run -d --name personal-ai-assistant -p 0.0.0.0:5001:5001 \\"
echo "    -v ollama-data:/root/.ollama -v \$(pwd)/resources:/app/resources \\"
echo "    --env-file backend/.env personal-ai-assistant:latest"
echo ""
echo -e "${BLUE}Or with external env vars:${NC}"
echo "  export PINECONE_API_KEY=xxx && export SUPABASE_URL=xxx && ./docker-run.sh"

