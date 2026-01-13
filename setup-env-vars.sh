#!/bin/bash

# Script to set up environment variables for Azure Container App from .env file
# Usage: ./setup-env-vars.sh

set -e

# Configuration - Update these values for your setup
APP_NAME="glaze-web-app"
RG="divyanshu-ai-rg"
ENV_FILE="backend/.env"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}🔧 Setting up environment variables for Azure Container App${NC}\n"
echo -e "${BLUE}App Name: ${APP_NAME}${NC}"
echo -e "${BLUE}Resource Group: ${RG}${NC}"
echo -e "${BLUE}Environment File: ${ENV_FILE}${NC}\n"

# Check if .env file exists
if [ ! -f "$ENV_FILE" ]; then
    echo -e "${RED}❌ Error: ${ENV_FILE} file not found!${NC}"
    echo -e "${YELLOW}💡 Please create a ${ENV_FILE} file or update ENV_FILE variable in the script${NC}"
    exit 1
fi

# Check if Azure CLI is installed
if ! command -v az &> /dev/null; then
    echo -e "${RED}❌ Error: Azure CLI not found!${NC}"
    echo -e "${YELLOW}💡 Please install Azure CLI: https://docs.microsoft.com/cli/azure/install-azure-cli${NC}"
    exit 1
fi

# Check if logged in to Azure
if ! az account show &> /dev/null; then
    echo -e "${YELLOW}⚠️  Not logged in to Azure. Please run: az login${NC}"
    exit 1
fi

# 1) Turn .env into: --secrets key=value key2=value2 ...
SECRETS_ARGS=()
KEY_TO_SECRET=()
VAR_COUNT=0

echo -e "${BLUE}📖 Reading environment variables from ${ENV_FILE}...${NC}"

while IFS= read -r line || [ -n "$line" ]; do
  # trim
  line="$(echo "$line" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
  # skip blanks/comments
  [ -z "$line" ] && continue
  echo "$line" | grep -qE '^(#|//)' && continue
  # only KEY=VALUE
  echo "$line" | grep -q '=' || continue

  key="${line%%=*}"
  val="${line#*=}"

  # strip surrounding quotes
  val="$(echo "$val" | sed -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//")"

  # secret name rules -> lowercase + hyphen safe
  secret_name="$(echo "$key" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9-]/-/g')"

  SECRETS_ARGS+=("$secret_name=$val")
  KEY_TO_SECRET+=("$key=$secret_name")
  VAR_COUNT=$((VAR_COUNT + 1))
  
  echo -e "  ${GREEN}✓${NC} Found: ${key} → ${secret_name}"
done < "$ENV_FILE"

if [ $VAR_COUNT -eq 0 ]; then
    echo -e "${YELLOW}⚠️  No environment variables found in ${ENV_FILE}${NC}"
    exit 1
fi

echo -e "\n${BLUE}📦 Found ${VAR_COUNT} environment variable(s)${NC}\n"

# 2) Set secrets on container app
echo -e "${BLUE}🔐 Setting secrets on Container App...${NC}"
if az containerapp secret set \
  -n "$APP_NAME" -g "$RG" \
  --secrets "${SECRETS_ARGS[@]}" 2>&1; then
    echo -e "${GREEN}✅ Secrets set successfully${NC}\n"
else
    echo -e "${RED}❌ Failed to set secrets${NC}"
    exit 1
fi

# 3) Map env vars to secretrefs (creates a new revision)
echo -e "${BLUE}🔗 Mapping environment variables to secret references...${NC}"
SET_ENV_ARGS=()
for kv in "${KEY_TO_SECRET[@]}"; do
  key="${kv%%=*}"
  secret_name="${kv#*=}"
  SET_ENV_ARGS+=("$key=secretref:$secret_name")
done

if az containerapp update \
  -n "$APP_NAME" -g "$RG" \
  --set-env-vars "${SET_ENV_ARGS[@]}" 2>&1; then
    echo -e "${GREEN}✅ Environment variables mapped successfully${NC}\n"
else
    echo -e "${RED}❌ Failed to map environment variables${NC}"
    exit 1
fi

echo -e "${GREEN}✨ Environment setup complete!${NC}"
echo -e "${BLUE}📝 A new revision has been created for ${APP_NAME}${NC}\n"


