# What is Oryx and Why Is It Running?

## What is Oryx?

**Oryx** is Microsoft's **automatic build system** for Azure Web Apps. It's designed to make deployment easier by automatically:

1. **Detecting your app type** (Python, Node.js, .NET, etc.)
2. **Installing dependencies** (e.g., `pip install -r requirements.txt` for Python)
3. **Building your app** (if needed)
4. **Setting up the runtime environment**

Think of it as Azure's "smart assistant" that tries to figure out what your app needs and sets it up automatically.

## How Does Oryx Get Enabled?

**Oryx is enabled by DEFAULT** when you create an Azure Web App. You don't explicitly enable it - it's just there, waiting to help.

### When Oryx Runs

Oryx runs at **TWO different times**:

#### 1. During Deployment (SCM Build)
- **When**: When you deploy code (via GitHub Actions, Azure CLI, or portal)
- **What it does**: 
  - Detects Python files
  - Looks for `requirements.txt`
  - Runs `pip install -r requirements.txt`
  - Creates a virtual environment (`antenv`)
  - Builds your app if needed
- **Controlled by**: `SCM_DO_BUILD_DURING_DEPLOYMENT` app setting
  - Default: `true` (enabled)
  - Set to `false` to disable

#### 2. During Container Startup
- **When**: Every time your container starts/restarts
- **What it does**:
  - Creates a startup script wrapper
  - Sets up Python paths
  - Prepares the environment
  - Then runs your startup command
- **Controlled by**: `ENABLE_ORYX_BUILD` app setting
  - Default: `true` (enabled) - **This is why it's still running!**
  - Set to `false` to disable

## Why Is Oryx Still Running in Your Case?

Looking at your logs:
```
Launching oryx with: create-script -appPath /home/site/wwwroot...
```

This is **Stage 2** (container startup). Even though you might have disabled deployment-time Oryx, **startup-time Oryx is still enabled**.

### The Problem

1. **You're using `uv` and `pyproject.toml`** (modern Python dependency management)
2. **Oryx expects `requirements.txt`** (traditional Python dependency management)
3. **Oryx runs BEFORE your `startup.sh`**, so it:
   - Tries to use `requirements.txt` (which might be outdated)
   - Creates its own virtual environment (`antenv`)
   - Sets up Python paths
   - Then runs your `startup.sh`, but the environment is already "contaminated"

## Why Disable Oryx?

For your setup, you want to disable Oryx because:

1. ✅ **You use `uv`** - Faster, more reliable than pip
2. ✅ **You use `pyproject.toml`** - Modern Python standard
3. ✅ **You have `startup.sh`** - You want full control
4. ❌ **Oryx uses `requirements.txt`** - Conflicts with your setup
5. ❌ **Oryx creates `antenv`** - You want `.venv` from uv

## How to Disable Oryx Completely

You need to disable it at **BOTH stages**:

### Option 1: Azure Portal (Easiest)

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to your Web App (`glaze`)
3. Go to **Configuration** → **Application settings**
4. Add/Edit these settings:
   - `SCM_DO_BUILD_DURING_DEPLOYMENT` = `false` (disables deployment-time Oryx)
   - `ENABLE_ORYX_BUILD` = `false` (disables startup-time Oryx) ⭐ **This is the key one!**
5. Click **Save** (restarts the app)

### Option 2: Azure CLI

```bash
RG=$(az webapp show --name glaze --query resourceGroup -o tsv)

az webapp config appsettings set \
  --name glaze \
  --resource-group $RG \
  --settings \
    SCM_DO_BUILD_DURING_DEPLOYMENT=false \
    ENABLE_ORYX_BUILD=false
```

### Option 3: Use the Script

```bash
APP_NAME=glaze .github/workflows/force-disable-oryx.sh
```

## What Happens After Disabling Oryx?

Once Oryx is disabled:

1. ✅ **No more Oryx interference** - Your `startup.sh` runs directly
2. ✅ **`uv` takes over** - Installs dependencies from `pyproject.toml`
3. ✅ **Clean environment** - Uses `.venv` created by uv
4. ✅ **Full control** - You manage everything via `startup.sh`

### Expected Logs (After Disabling Oryx)

```
📥 Installing uv...
📦 Syncing dependencies with uv...
🚀 Starting application...
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8080
```

### What You WON'T See Anymore

```
❌ Launching oryx with...
❌ Using packages from virtual environment antenv
❌ Requirement already satisfied: fastapi==... (from -r requirements.txt
```

## When Should You Keep Oryx Enabled?

Keep Oryx enabled if:
- ✅ You use `requirements.txt` (not `pyproject.toml`)
- ✅ You use `pip` (not `uv`)
- ✅ You want Azure to handle everything automatically
- ✅ You don't have a custom `startup.sh`

## Summary

- **Oryx** = Azure's automatic build system (enabled by default)
- **Why it's running** = It's enabled by default at both deployment and startup
- **Why disable it** = You use `uv` + `pyproject.toml`, not `pip` + `requirements.txt`
- **How to disable** = Set `SCM_DO_BUILD_DURING_DEPLOYMENT=false` AND `ENABLE_ORYX_BUILD=false`
- **The key setting** = `ENABLE_ORYX_BUILD=false` (this stops startup-time Oryx)

## Quick Check

To see if Oryx is enabled:

```bash
RG=$(az webapp show --name glaze --query resourceGroup -o tsv)

az webapp config appsettings list \
  --name glaze \
  --resource-group $RG \
  --query "[?name=='SCM_DO_BUILD_DURING_DEPLOYMENT' || name=='ENABLE_ORYX_BUILD']" \
  -o table
```

Both should show `false` to be fully disabled.

