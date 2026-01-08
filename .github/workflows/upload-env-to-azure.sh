#!/bin/bash
# Upload environment variables from JSON file to Azure Web App
# Usage: ./upload-env-to-azure.sh <resource-group> <app-name> [json-file]

set -e

RESOURCE_GROUP=${1:-"your-resource-group"}
APP_NAME=${2:-"glaze"}
JSON_FILE=${3:-".github/workflows/azure-env-from-local.json"}

if [ ! -f "$JSON_FILE" ]; then
    echo "❌ Error: JSON file not found: $JSON_FILE"
    echo ""
    echo "First, convert your .env file to JSON:"
    echo "  python3 .github/workflows/env-to-json.py backend/.env"
    exit 1
fi

echo "📝 Uploading environment variables to Azure Web App"
echo "   App: $APP_NAME"
echo "   Resource Group: $RESOURCE_GROUP"
echo "   JSON File: $JSON_FILE"
echo ""

# Check if jq is installed
if ! command -v jq &> /dev/null; then
    echo "⚠️  jq not found. Installing..."
    if [[ "$OSTYPE" == "darwin"* ]]; then
        brew install jq
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        sudo apt-get update && sudo apt-get install -y jq
    else
        echo "❌ Please install jq manually: https://stedolan.github.io/jq/download/"
        exit 1
    fi
fi

# Convert JSON to Azure CLI format
SETTINGS=$(cat "$JSON_FILE" | jq -r 'to_entries | map("\(.key)=\(.value)") | join(" ")')

if [ -z "$SETTINGS" ]; then
    echo "❌ Error: Failed to parse JSON file"
    exit 1
fi

# Add ENVIRONMENT=production if not present
if ! grep -q "ENVIRONMENT" "$JSON_FILE"; then
    SETTINGS="$SETTINGS ENVIRONMENT=production"
    echo "ℹ️  Added ENVIRONMENT=production"
fi

echo "📤 Setting environment variables..."
az webapp config appsettings set \
  --resource-group "$RESOURCE_GROUP" \
  --name "$APP_NAME" \
  --settings $SETTINGS

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Environment variables uploaded successfully!"
    echo "🔄 Restarting app..."
    az webapp restart --name "$APP_NAME" --resource-group "$RESOURCE_GROUP"
    echo ""
    echo "✅ Done! Your app should be running with the new environment variables."
else
    echo "❌ Failed to upload environment variables"
    exit 1
fi

