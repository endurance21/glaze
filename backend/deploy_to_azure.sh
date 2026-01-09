#!/bin/bash
# Script to package the application for Azure Web App deployment

set -e

echo "📦 Preparing Azure Web App deployment package..."

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Create deployment directory
DEPLOY_DIR="azure_deploy"
ZIP_FILE="azure_deploy.zip"

echo -e "${BLUE}🧹 Cleaning up old deployment files...${NC}"
rm -rf "$DEPLOY_DIR" "$ZIP_FILE"

echo -e "${BLUE}📁 Creating deployment directory...${NC}"
mkdir -p "$DEPLOY_DIR"

# Copy necessary files
echo -e "${BLUE}📋 Copying application files...${NC}"
cp -r app "$DEPLOY_DIR/"
cp main.py "$DEPLOY_DIR/"
cp requirements.txt "$DEPLOY_DIR/"
cp startup.sh "$DEPLOY_DIR/"
cp .deployment "$DEPLOY_DIR/" 2>/dev/null || echo "⚠️  .deployment file not found, creating..."
[ ! -f "$DEPLOY_DIR/.deployment" ] && echo "[config]
SCM_DO_BUILD_DURING_DEPLOYMENT=true" > "$DEPLOY_DIR/.deployment"

# Make startup script executable
chmod +x "$DEPLOY_DIR/startup.sh"

# Create .deployment file if it doesn't exist
if [ ! -f "$DEPLOY_DIR/.deployment" ]; then
    echo "[config]
SCM_DO_BUILD_DURING_DEPLOYMENT=true" > "$DEPLOY_DIR/.deployment"
fi

# Exclude unnecessary files
echo -e "${BLUE}🗑️  Removing unnecessary files...${NC}"
find "$DEPLOY_DIR" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find "$DEPLOY_DIR" -type d -name "*.pyc" -delete 2>/dev/null || true
find "$DEPLOY_DIR" -type f -name "*.pyc" -delete 2>/dev/null || true
find "$DEPLOY_DIR" -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
find "$DEPLOY_DIR" -type d -name ".venv" -exec rm -rf {} + 2>/dev/null || true
find "$DEPLOY_DIR" -type d -name "venv" -exec rm -rf {} + 2>/dev/null || true

# Create zip file
echo -e "${BLUE}📦 Creating zip file...${NC}"
cd "$DEPLOY_DIR"
zip -r "../$ZIP_FILE" . -q
cd ..

echo -e "${GREEN}✅ Deployment package created: $ZIP_FILE${NC}"
echo -e "${YELLOW}📝 Next steps:${NC}"
echo -e "   1. Go to Azure Portal > Your Web App > Deployment Center"
echo -e "   2. Choose 'Zip Deploy' or use Azure CLI:"
echo -e "      az webapp deployment source config-zip \\"
echo -e "        --resource-group <your-resource-group> \\"
echo -e "        --name <your-app-name> \\"
echo -e "        --src $ZIP_FILE"
echo -e ""
echo -e "${YELLOW}⚠️  Don't forget to set environment variables in Azure Portal:${NC}"
echo -e "   - PINECONE_API_KEY"
echo -e "   - PINECONE_INDEX_NAME"
echo -e "   - LLM_PROVIDER (set to 'azure' for Azure OpenAI)"
echo -e "   - AZURE_OPENAI_API_KEY"
echo -e "   - AZURE_OPENAI_ENDPOINT"
echo -e "   - AZURE_OPENAI_DEPLOYMENT_NAME"
echo -e "   - AZURE_OPENAI_API_VERSION (optional, default: 2024-02-15-preview)"
echo -e "   - SUPABASE_URL (if using Supabase)"
echo -e "   - SUPABASE_KEY (if using Supabase)"
echo -e "   - TAVILY_API_KEY (if using web search)"


