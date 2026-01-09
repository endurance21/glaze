#!/bin/bash
# Script to set Azure Web App environment variables from JSON file
# Usage: ./set-azure-env-variables.sh <resource-group> <app-name> [env-file.json]

RESOURCE_GROUP=${1:-"your-resource-group"}
APP_NAME=${2:-"glaze"}
ENV_FILE=${3:-".github/workflows/azure-env-variables.json"}

if [ ! -f "$ENV_FILE" ]; then
    echo "❌ Error: Environment file not found: $ENV_FILE"
    exit 1
fi

echo "📝 Setting environment variables for $APP_NAME in resource group $RESOURCE_GROUP"
echo "📄 Using file: $ENV_FILE"
echo ""

# Convert JSON to Azure CLI format
# Read JSON and create settings string
SETTINGS=$(cat "$ENV_FILE" | jq -r 'to_entries | map("\(.key)=\(.value)") | join(" ")')

if [ -z "$SETTINGS" ]; then
    echo "❌ Error: Failed to parse JSON file"
    exit 1
fi

# Set all variables at once
az webapp config appsettings set \
  --resource-group "$RESOURCE_GROUP" \
  --name "$APP_NAME" \
  --settings $SETTINGS

if [ $? -eq 0 ]; then
    echo "✅ Environment variables set successfully!"
    echo "🔄 Restarting app..."
    az webapp restart --name "$APP_NAME" --resource-group "$RESOURCE_GROUP"
else
    echo "❌ Failed to set environment variables"
    exit 1
fi


