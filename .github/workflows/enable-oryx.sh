#!/bin/bash
# Enable Oryx build system - Use Oryx with requirements.txt

set -e

APP_NAME="${APP_NAME:-glaze}"
RESOURCE_GROUP="${RESOURCE_GROUP:-}"

echo "✅ ENABLING Oryx build system for: $APP_NAME"
echo "=========================================="

# Get resource group if not provided
if [ -z "$RESOURCE_GROUP" ]; then
    echo "📋 Finding resource group..."
    RESOURCE_GROUP=$(az webapp show --name "$APP_NAME" --query resourceGroup -o tsv 2>/dev/null || echo "")
    if [ -z "$RESOURCE_GROUP" ]; then
        echo "❌ ERROR: Could not find app '$APP_NAME'"
        echo "   Make sure you're logged in: az login"
        exit 1
    fi
    echo "✅ Found resource group: $RESOURCE_GROUP"
fi

echo ""
echo "🔧 Removing Oryx-disabling settings (enabling Oryx)..."
# Remove the settings that disable Oryx (or set them to true)
az webapp config appsettings set \
    --name "$APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --settings \
        SCM_DO_BUILD_DURING_DEPLOYMENT=true \
        ENABLE_ORYX_BUILD=true \
    --output none

if [ $? -eq 0 ]; then
    echo "✅ Oryx enabled!"
else
    echo "⚠️  Note: Settings might already be at defaults (Oryx is enabled by default)"
fi

echo ""
echo "🔧 Setting startup command..."
az webapp config set \
    --name "$APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --startup-file "bash startup.sh" \
    --output none

if [ $? -eq 0 ]; then
    echo "✅ Startup command set!"
else
    echo "❌ Failed to set startup command"
    exit 1
fi

echo ""
echo "🔄 Restarting app..."
az webapp restart --name "$APP_NAME" --resource-group "$RESOURCE_GROUP" --output none

if [ $? -eq 0 ]; then
    echo "✅ App restarted!"
    echo ""
    echo "⏳ Wait 30-60 seconds for Oryx to build, then check logs:"
    echo "   az webapp log tail --name $APP_NAME --resource-group $RESOURCE_GROUP"
    echo ""
    echo "You should see:"
    echo "   ✅ Launching oryx with..."
    echo "   ✅ Using packages from virtual environment antenv"
    echo "   ✅ Requirement already satisfied: fastapi==..."
    echo "   ✅ 🚀 Starting application..."
else
    echo "❌ Failed to restart app"
    exit 1
fi

