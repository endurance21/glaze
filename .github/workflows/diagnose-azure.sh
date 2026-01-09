#!/bin/bash
# Comprehensive Azure Web App Diagnostic Script
# This will check everything and tell you what's wrong

set -e

APP_NAME="${APP_NAME:-glaze}"
RESOURCE_GROUP="${RESOURCE_GROUP:-divyanshu-ai-rg}"

echo "🔍 Azure Web App Diagnostic Tool"
echo "=================================="
echo "App Name: $APP_NAME"
echo ""

# Get resource group if not provided
if [ -z "$RESOURCE_GROUP" ]; then
    echo "📋 Finding resource group..."
    RESOURCE_GROUP=$(az webapp show --name "$APP_NAME" --query resourceGroup -o tsv 2>/dev/null || echo "")
    if [ -z "$RESOURCE_GROUP" ]; then
        echo "❌ ERROR: Could not find app '$APP_NAME' or resource group"
        echo "   Make sure you're logged in: az login"
        echo "   Or provide resource group: RESOURCE_GROUP=<your-rg> $0"
        exit 1
    fi
    echo "✅ Found resource group: $RESOURCE_GROUP"
fi

echo ""
echo "=================================="
echo "1️⃣  CHECKING APP STATUS"
echo "=================================="

APP_STATE=$(az webapp show --name "$APP_NAME" --resource-group "$RESOURCE_GROUP" --query state -o tsv 2>/dev/null || echo "Unknown")
echo "App State: $APP_STATE"

if [ "$APP_STATE" != "Running" ]; then
    echo "⚠️  WARNING: App is not running!"
    echo "   Try: az webapp start --name $APP_NAME --resource-group $RESOURCE_GROUP"
fi

echo ""
echo "=================================="
echo "2️⃣  CHECKING STARTUP COMMAND"
echo "=================================="

STARTUP_CMD=$(az webapp config show --name "$APP_NAME" --resource-group "$RESOURCE_GROUP" --query linuxFxVersion -o tsv 2>/dev/null || echo "Not set")
echo "Startup Command: $STARTUP_CMD"

if [ "$STARTUP_CMD" != "bash startup.sh" ] && [ "$STARTUP_CMD" != "bash /home/site/wwwroot/startup.sh" ]; then
    echo "❌ PROBLEM: Startup command is not set correctly!"
    echo "   Current: $STARTUP_CMD"
    echo "   Should be: bash startup.sh"
    echo ""
    echo "   Fix with:"
    echo "   az webapp config set \\"
    echo "     --name $APP_NAME \\"
    echo "     --resource-group $RESOURCE_GROUP \\"
    echo "     --startup-file 'bash startup.sh'"
else
    echo "✅ Startup command is correct"
fi

echo ""
echo "=================================="
echo "3️⃣  CHECKING ORYX SETTINGS"
echo "=================================="

SCM_BUILD=$(az webapp config appsettings list \
    --name "$APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --query "[?name=='SCM_DO_BUILD_DURING_DEPLOYMENT'].value" -o tsv 2>/dev/null || echo "not set")

ENABLE_ORYX=$(az webapp config appsettings list \
    --name "$APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --query "[?name=='ENABLE_ORYX_BUILD'].value" -o tsv 2>/dev/null || echo "not set")

echo "SCM_DO_BUILD_DURING_DEPLOYMENT: $SCM_BUILD"
echo "ENABLE_ORYX_BUILD: $ENABLE_ORYX"

if [ "$SCM_BUILD" != "false" ] || [ "$ENABLE_ORYX" != "false" ]; then
    echo "⚠️  WARNING: Oryx might still be running!"
    echo "   Set both to 'false' to disable Oryx:"
    echo ""
    echo "   az webapp config appsettings set \\"
    echo "     --name $APP_NAME \\"
    echo "     --resource-group $RESOURCE_GROUP \\"
    echo "     --settings SCM_DO_BUILD_DURING_DEPLOYMENT=false ENABLE_ORYX_BUILD=false"
else
    echo "✅ Oryx is disabled"
fi

echo ""
echo "=================================="
echo "4️⃣  CHECKING CRITICAL ENV VARS"
echo "=================================="

ENV_VARS=$(az webapp config appsettings list \
    --name "$APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --query "[?name=='ENVIRONMENT' || name=='LLM_PROVIDER' || name=='PINECONE_API_KEY' || name=='AZURE_OPENAI_API_KEY'].{name:name, value:value}" \
    -o table 2>/dev/null || echo "Error fetching")

echo "$ENV_VARS"

ENVIRONMENT=$(az webapp config appsettings list \
    --name "$APP_NAME" \
    --resource-group "$RESOURCE_GROUP" \
    --query "[?name=='ENVIRONMENT'].value" -o tsv 2>/dev/null || echo "")

if [ "$ENVIRONMENT" != "production" ]; then
    echo "⚠️  WARNING: ENVIRONMENT is not set to 'production'"
    echo "   This is required for serving the frontend!"
fi

echo ""
echo "=================================="
echo "5️⃣  CHECKING RECENT LOGS"
echo "=================================="

echo "Fetching last 20 lines of logs..."
echo ""

LOG_OUTPUT=$(az webapp log tail --name "$APP_NAME" --resource-group "$RESOURCE_GROUP" --timeout 5 2>&1 | tail -20 || echo "Could not fetch logs")

if echo "$LOG_OUTPUT" | grep -q "INFO:.*Started server process"; then
    echo "✅ App appears to be running (found 'Started server process')"
elif echo "$LOG_OUTPUT" | grep -q "ERROR\|Exception\|Traceback"; then
    echo "❌ ERRORS FOUND in logs!"
    echo "$LOG_OUTPUT" | grep -i "error\|exception\|traceback" | head -5
else
    echo "📋 Recent log output:"
    echo "$LOG_OUTPUT"
fi

echo ""
echo "=================================="
echo "6️⃣  TESTING HEALTH ENDPOINT"
echo "=================================="

HEALTH_URL="https://${APP_NAME}.azurewebsites.net/health"
echo "Testing: $HEALTH_URL"

HEALTH_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" "$HEALTH_URL" 2>/dev/null || echo "000")

if [ "$HEALTH_RESPONSE" = "200" ]; then
    echo "✅ Health endpoint is responding!"
    curl -s "$HEALTH_URL" | head -1
elif [ "$HEALTH_RESPONSE" = "000" ]; then
    echo "❌ Cannot connect to app (connection failed)"
    echo "   App might not be running or not listening on the correct port"
elif [ "$HEALTH_RESPONSE" = "502" ] || [ "$HEALTH_RESPONSE" = "503" ]; then
    echo "❌ Bad Gateway / Service Unavailable"
    echo "   App is likely crashing on startup - check logs!"
else
    echo "⚠️  Health endpoint returned: HTTP $HEALTH_RESPONSE"
fi

echo ""
echo "=================================="
echo "📋 SUMMARY & NEXT STEPS"
echo "=================================="
echo ""

ISSUES=0

if [ "$APP_STATE" != "Running" ]; then
    echo "❌ Issue #$((++ISSUES)): App is not running"
    echo "   Fix: az webapp start --name $APP_NAME --resource-group $RESOURCE_GROUP"
fi

if [ "$STARTUP_CMD" != "bash startup.sh" ] && [ "$STARTUP_CMD" != "bash /home/site/wwwroot/startup.sh" ]; then
    echo "❌ Issue #$((++ISSUES)): Startup command not set"
    echo "   Fix: az webapp config set --name $APP_NAME --resource-group $RESOURCE_GROUP --startup-file 'bash startup.sh'"
fi

if [ "$SCM_BUILD" != "false" ] || [ "$ENABLE_ORYX" != "false" ]; then
    echo "⚠️  Issue #$((++ISSUES)): Oryx might be interfering"
    echo "   Fix: Set SCM_DO_BUILD_DURING_DEPLOYMENT=false and ENABLE_ORYX_BUILD=false"
fi

if [ "$ENVIRONMENT" != "production" ]; then
    echo "⚠️  Issue #$((++ISSUES)): ENVIRONMENT not set to production"
    echo "   Fix: Set ENVIRONMENT=production in Application settings"
fi

if [ "$HEALTH_RESPONSE" != "200" ]; then
    echo "❌ Issue #$((++ISSUES)): Health endpoint not responding"
    echo "   Check logs: az webapp log tail --name $APP_NAME --resource-group $RESOURCE_GROUP"
fi

if [ $ISSUES -eq 0 ]; then
    echo "✅ Everything looks good! If app still doesn't work:"
    echo "   1. Check full logs: az webapp log tail --name $APP_NAME --resource-group $RESOURCE_GROUP"
    echo "   2. Restart app: az webapp restart --name $APP_NAME --resource-group $RESOURCE_GROUP"
    echo "   3. Check Kudu console: Azure Portal > Advanced Tools (Kudu) > Debug console"
else
    echo ""
    echo "🔧 Fix the issues above, then run this script again to verify"
fi

echo ""
echo "=================================="
echo "📚 Useful Commands"
echo "=================================="
echo ""
echo "View logs:"
echo "  az webapp log tail --name $APP_NAME --resource-group $RESOURCE_GROUP"
echo ""
echo "Restart app:"
echo "  az webapp restart --name $APP_NAME --resource-group $RESOURCE_GROUP"
echo ""
echo "View all app settings:"
echo "  az webapp config appsettings list --name $APP_NAME --resource-group $RESOURCE_GROUP -o table"
echo ""
echo "Test health endpoint:"
echo "  curl https://${APP_NAME}.azurewebsites.net/health"
echo ""

