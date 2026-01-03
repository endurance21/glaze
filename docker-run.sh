#!/bin/bash
# Run Docker container for Personal AI Assistant
# Supports environment variables from .env files OR external environment variables

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

IMAGE_NAME="personal-ai-assistant:latest"
CONTAINER_NAME="personal-ai-assistant"
PORT="${PORT:-5001}"

# Check if image exists
if ! docker image inspect $IMAGE_NAME &> /dev/null; then
    echo -e "${YELLOW}⚠️  Image not found. Building...${NC}"
    ./docker-build.sh
fi

# Check if container is already running
if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
        echo -e "${YELLOW}⚠️  Container is already running${NC}"
        echo "Stop it first with: ./docker-stop.sh (or docker stop $CONTAINER_NAME)"
        exit 1
    else
        echo -e "${YELLOW}⚠️  Container exists but is stopped. Removing...${NC}"
        docker rm $CONTAINER_NAME
    fi
fi

echo -e "${BLUE}🚀 Starting Docker container...${NC}"

# Build environment variable arguments
ENV_ARGS=""

# Load from .env files if they exist (optional)
if [ -f "backend/.env" ]; then
    echo -e "${GREEN}📝 Loading environment variables from backend/.env${NC}"
    while IFS='=' read -r key value || [ -n "$key" ]; do
        # Skip comments and empty lines
        [[ "$key" =~ ^[[:space:]]*# ]] && continue
        [[ -z "${key// }" ]] && continue
        # Remove quotes from value if present
        value=$(echo "$value" | sed -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//")
        ENV_ARGS="$ENV_ARGS -e $key=$value"
    done < backend/.env
elif [ -f ".env" ]; then
    echo -e "${GREEN}📝 Loading environment variables from .env${NC}"
    while IFS='=' read -r key value || [ -n "$key" ]; do
        [[ "$key" =~ ^[[:space:]]*# ]] && continue
        [[ -z "${key// }" ]] && continue
        value=$(echo "$value" | sed -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//")
        ENV_ARGS="$ENV_ARGS -e $key=$value"
    done < .env
else
    echo -e "${YELLOW}ℹ️  No .env files found. Using external environment variables.${NC}"
fi

# Pass through common environment variables if they exist in the shell
# This allows setting them externally: export PINECONE_API_KEY=xxx && ./docker-run.sh
for var in PINECONE_API_KEY PINECONE_INDEX_NAME SUPABASE_URL SUPABASE_KEY SUPABASE_SERVICE_ROLE_KEY TAVILY_API_KEY CORS_ORIGINS_STR AUTH_REDIRECT_URL OLLAMA_EMBEDDING_MODEL OLLAMA_MODEL; do
    if [ -n "${!var}" ]; then
        ENV_ARGS="$ENV_ARGS -e $var=${!var}"
    fi
done

# Create named volume for Ollama if it doesn't exist
if ! docker volume ls --format '{{.Name}}' | grep -q "^ollama-data$"; then
    echo -e "${BLUE}📦 Creating named volume for Ollama models...${NC}"
    docker volume create ollama-data
fi

# Create resources directory if it doesn't exist
mkdir -p resources

# Run the container with port binding, volumes, and environment variables
echo -e "${BLUE}🐳 Running container with:${NC}"
echo "  Port: 0.0.0.0:$PORT -> 5001"
echo "  Volume: ollama-data -> /root/.ollama"
echo "  Volume: ./resources -> /app/resources"
echo ""

docker run -d \
    --name $CONTAINER_NAME \
    -p "0.0.0.0:${PORT}:5001" \
    -v ollama-data:/root/.ollama \
    -v "$(pwd)/resources:/app/resources" \
    -e PORT=5001 \
    -e ENVIRONMENT=production \
    -e OLLAMA_BASE_URL=http://localhost:11434 \
    $ENV_ARGS \
    --restart unless-stopped \
    $IMAGE_NAME

echo -e "${GREEN}✅ Container started!${NC}"
echo ""
echo -e "${BLUE}📊 Container info:${NC}"
echo "  Name: $CONTAINER_NAME"
echo "  Image: $IMAGE_NAME"
echo "  Port: http://localhost:${PORT}"
echo ""
echo -e "${BLUE}Useful commands:${NC}"
echo "  Stop:         ./docker-stop.sh (or docker stop $CONTAINER_NAME)"
echo "  View logs:    docker logs -f $CONTAINER_NAME"
echo "  Start:        docker start $CONTAINER_NAME"
echo "  Remove:       docker rm -f $CONTAINER_NAME"
echo "  Shell:        docker exec -it $CONTAINER_NAME /bin/bash"
echo "  Inspect:      docker inspect $CONTAINER_NAME"
echo ""
echo -e "${YELLOW}💡 First startup may take 2-5 minutes (Ollama models downloading)${NC}"
echo -e "${YELLOW}💡 Check logs: docker logs -f $CONTAINER_NAME${NC}"

