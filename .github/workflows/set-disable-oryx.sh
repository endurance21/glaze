#!/bin/bash
# Script to disable Oryx build in Azure Web App
# This prevents Oryx from using requirements.txt and lets uv handle dependencies

set -e

APP_NAME="${APP_NAME:-glaze}"
RESOURCE_GROUP="${RESOURCE_GROUP:-}"

echo "🔧 Disabling Oryx build for Azure Web App: $APP_NAME"

# Get resource group if not provided
if [ -z "$RESOURCE_GROUP" ]; then
    echo "📋 Finding resource group for $APP_NAME..."
    RESOURCE_GROUP=$(az webapp show --name "$APP_NAME" --query resourceGroup -o tsv)
    if [ -z "$RESOURCE_GROUP" ]; then
        echo "❌ Error: Could not find resource group. Please set RESOURCE_GROUP environment variable."
        exit 1
    fi
    echo "✅ Found resource group: $RESOURCE_GROUP"
fi

# Set the app settings to disable Oryx (both during deployment AND startup)
echo "🚫 Disabling Oryx during deployment and startup..."
az webapp config appsettings set \
    --name "$APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --settings \
        SCM_DO_BUILD_DURING_DEPLOYMENT=false \
        ENABLE_ORYX_BUILD=false \
    --output none

if [ $? -eq 0 ]; then
    echo "✅ Successfully disabled Oryx build!"
    echo ""
    echo "📝 Next steps:"
    echo "   1. Verify startup command is set to: bash startup.sh"
    echo "   2. Restart the app if needed"
    echo "   3. Check deployment logs - you should see uv commands, not pip/requirements.txt"
else
    echo "❌ Failed to set app setting. Make sure you're logged in: az login"
    exit 1
fi

