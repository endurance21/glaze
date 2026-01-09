#!/bin/bash
# Force disable Oryx - This MUST be run to stop Oryx from interfering

set -e

APP_NAME="${APP_NAME:-glaze}"
RESOURCE_GROUP="${RESOURCE_GROUP:-}"

echo "🚫 FORCE DISABLING Oryx for: $APP_NAME"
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
echo "🔧 Setting app settings to disable Oryx..."
az webapp config appsettings set \
    --name "$APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --settings \
        SCM_DO_BUILD_DURING_DEPLOYMENT=false \
        ENABLE_ORYX_BUILD=false \
    --output none

if [ $? -eq 0 ]; then
    echo "✅ Oryx disabled!"
else
    echo "❌ Failed to set app settings"
    exit 1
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
echo "🔄 Restarting app (this will apply the changes)..."
az webapp restart --name "$APP_NAME" --resource-group "$RESOURCE_GROUP" --output none

if [ $? -eq 0 ]; then
    echo "✅ App restarted!"
    echo ""
    echo "⏳ Wait 30-60 seconds for the app to start, then check logs:"
    echo "   az webapp log tail --name $APP_NAME --resource-group $RESOURCE_GROUP"
    echo ""
    echo "You should see:"
    echo "   ✅ 📥 Installing uv..."
    echo "   ✅ 📦 Syncing dependencies with uv..."
    echo "   ✅ 🚀 Starting application..."
    echo ""
    echo "You should NOT see:"
    echo "   ❌ Launching oryx with..."
    echo "   ❌ Using packages from virtual environment antenv"
    echo "   ❌ Requirement already satisfied... (from -r requirements.txt"
else
    echo "❌ Failed to restart app"
    exit 1
fi

