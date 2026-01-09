# Using Oryx Build System (Simpler Approach)

We're now using **Oryx** (Azure's default build system) with `requirements.txt`. This is simpler and works out of the box!

## How It Works

1. **Oryx automatically:**
   - Detects Python app
   - Installs dependencies from `requirements.txt`
   - Creates virtual environment (`antenv`)
   - Sets up Python paths

2. **Your `startup.sh`:**
   - Uses Oryx's virtual environment (`antenv`)
   - Starts the app with uvicorn

## Setup Steps

### 1. Make Sure Oryx is Enabled

Oryx is enabled by default, but if you previously disabled it:

```bash
APP_NAME=glaze .github/workflows/enable-oryx.sh
```

Or manually:
```bash
RG=$(az webapp show --name glaze --query resourceGroup -o tsv)

az webapp config appsettings set \
  --name glaze \
  --resource-group $RG \
  --settings \
    SCM_DO_BUILD_DURING_DEPLOYMENT=true \
    ENABLE_ORYX_BUILD=true
```

### 2. Set Startup Command

```bash
az webapp config set \
  --name glaze \
  --resource-group $RG \
  --startup-file "bash startup.sh"
```

### 3. Deploy

Just push to main branch - GitHub Actions will deploy automatically.

## What Gets Deployed

- ✅ `backend/requirements.txt` - All Python dependencies
- ✅ `backend/startup.sh` - Startup script (uses Oryx's antenv)
- ✅ `backend/` - All your app code
- ✅ `dist/` - Frontend build

## Expected Logs

After deployment, you should see:

```
Launching oryx with: create-script...
Using packages from virtual environment antenv located at /tmp/.../antenv
Requirement already satisfied: fastapi==0.104.1
Requirement already satisfied: langchain-ollama>=0.1.0
...
🚀 Starting application with /tmp/.../antenv/bin/python
INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8080
```

## Troubleshooting

### If dependencies don't install:

1. Check `requirements.txt` has all packages
2. Check deployment logs for pip errors
3. Verify Python version matches (3.12)

### If app crashes on startup:

1. Check logs for import errors
2. Verify all environment variables are set
3. Test health endpoint: `curl https://glaze.azurewebsites.net/health`

### If Oryx doesn't run:

1. Check app settings:
   ```bash
   az webapp config appsettings list --name glaze --resource-group $RG \
     --query "[?name=='SCM_DO_BUILD_DURING_DEPLOYMENT' || name=='ENABLE_ORYX_BUILD']"
   ```
2. Both should be `true` or not set (defaults to true)

## Benefits of Using Oryx

✅ **Simple** - Works out of the box  
✅ **Automatic** - No manual dependency management  
✅ **Reliable** - Azure's tested build system  
✅ **Fast** - Caches dependencies between deployments  

## Adding New Dependencies

Just add to `requirements.txt`:

```txt
new-package==1.0.0
```

Then commit and push - Oryx will install it automatically on next deployment.

