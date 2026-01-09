# How to Disable Oryx Build in Azure Web App

**⚠️ CRITICAL: Oryx is still running and using `requirements.txt`!** You must disable it manually.

Oryx is Azure's automatic build system that runs during deployment. Since we're using `uv` for dependency management (like your local setup), we need to disable Oryx to prevent it from using `requirements.txt`.

## Why Disable Oryx?

- We use `uv` and `pyproject.toml` (not `requirements.txt`)
- Oryx automatically runs `pip install -r requirements.txt` during deployment
- This conflicts with our `uv`-based setup
- Disabling Oryx lets `startup.sh` handle everything with `uv`

## Method 1: Azure Portal (Easiest) ⭐ RECOMMENDED

**Oryx runs at TWO stages - you need to disable both:**

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to your Web App (e.g., `glaze`)
3. Go to **Configuration** → **Application settings**
4. Add/Edit these TWO settings:
   - `SCM_DO_BUILD_DURING_DEPLOYMENT` = `false` (disables Oryx during deployment)
   - `ENABLE_ORYX_BUILD` = `false` (disables Oryx during container startup)
5. Click **Save** (this will restart your app)
6. Wait for the restart to complete

## Method 2: Azure CLI

```bash
# Replace <your-rg> with your resource group name
# This disables Oryx at BOTH stages (deployment and startup)
az webapp config appsettings set \
  --name glaze \
  --resource-group <your-rg> \
  --settings \
    SCM_DO_BUILD_DURING_DEPLOYMENT=false \
    ENABLE_ORYX_BUILD=false
```

Or use the helper script:
```bash
APP_NAME=glaze .github/workflows/set-disable-oryx.sh
```

To find your resource group:
```bash
az webapp show --name glaze --query resourceGroup -o tsv
```

## Verify It's Disabled

After setting the app setting, check the deployment logs. You should **NOT** see:
- ❌ `Using packages from virtual environment antenv`
- ❌ `Requirement already satisfied: fastapi==... (from -r requirements.txt`
- ❌ Any `pip install -r requirements.txt` messages

Instead, you should see:
- ✅ `📥 Installing uv...`
- ✅ `📦 Syncing dependencies with uv...`
- ✅ `🚀 Starting application...`

## Troubleshooting

**If Oryx still runs:**
1. Make sure the app setting is saved (click Save in Azure Portal)
2. Wait for the app to restart
3. Check that `requirements.txt` is excluded from deployment (it is in our workflow)
4. Verify startup command is set to `bash startup.sh`

**If dependencies don't install:**
- Check that `pyproject.toml` and `uv.lock` are in the deployment
- Check startup logs for `uv sync` errors
- Verify `startup.sh` has execute permissions

