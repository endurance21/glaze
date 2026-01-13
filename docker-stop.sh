#!/bin/bash
# Stop Docker container for Personal AI Assistant

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

CONTAINER_NAME="personal-ai-assistant"

echo -e "${BLUE}🛑 Stopping Docker container...${NC}"

# Check if container exists
if ! docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo -e "${YELLOW}⚠️  Container '$CONTAINER_NAME' does not exist${NC}"
    exit 0
fi

# Check if container is running
if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
    echo -e "${BLUE}Stopping container: $CONTAINER_NAME${NC}"
    docker stop $CONTAINER_NAME
    echo -e "${GREEN}✅ Container stopped${NC}"
else
    echo -e "${YELLOW}⚠️  Container '$CONTAINER_NAME' is already stopped${NC}"
fi

echo ""
echo -e "${BLUE}Useful commands:${NC}"
echo "  Start:       docker start $CONTAINER_NAME"
echo "  Remove:      docker rm -f $CONTAINER_NAME"
echo "  View logs:   docker logs -f $CONTAINER_NAME"
echo "  Restart:     docker restart $CONTAINER_NAME"






