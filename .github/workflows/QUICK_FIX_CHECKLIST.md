# 🚨 Quick Fix Checklist - Azure Deployment

**Run this diagnostic first:**
```bash
APP_NAME=glaze .github/workflows/diagnose-azure.sh
```

This will tell you exactly what's wrong. Then follow the fixes below.

---

## ✅ Step-by-Step Fix Checklist

### Step 1: Check App Status
```bash
# Find your resource group
RG=$(az webapp show --name glaze --query resourceGroup -o tsv)

# Check if app is running
az webapp show --name glaze --resource-group $RG --query state
```

**If not running:**
```bash
az webapp start --name glaze --resource-group $RG
```

---

### Step 2: Set Startup Command (CRITICAL!)
```bash
az webapp config set \
  --name glaze \
  --resource-group $RG \
  --startup-file "bash startup.sh"
```

**Verify it's set:**
```bash
az webapp config show --name glaze --resource-group $RG --query linuxFxVersion
```
Should show: `"bash startup.sh"`

---

### Step 3: Disable Oryx (CRITICAL!)
```bash
az webapp config appsettings set \
  --name glaze \
  --resource-group $RG \
  --settings \
    SCM_DO_BUILD_DURING_DEPLOYMENT=false \
    ENABLE_ORYX_BUILD=false
```

**Verify:**
```bash
az webapp config appsettings list \
  --name glaze \
  --resource-group $RG \
  --query "[?name=='SCM_DO_BUILD_DURING_DEPLOYMENT' || name=='ENABLE_ORYX_BUILD']" \
  -o table
```
Both should show `false`

---

### Step 4: Set Critical Environment Variables
```bash
az webapp config appsettings set \
  --name glaze \
  --resource-group $RG \
  --settings \
    ENVIRONMENT=production \
    LLM_PROVIDER=azure
```

**Check what else you need:**
```bash
# View all current settings
az webapp config appsettings list --name glaze --resource-group $RG -o table
```

**Required variables (from your .env):**
- `ENVIRONMENT=production` ✅
- `LLM_PROVIDER=azure` ✅
- `PINECONE_API_KEY=...`
- `AZURE_OPENAI_API_KEY=...`
- `AZURE_OPENAI_ENDPOINT=...`
- `AZURE_OPENAI_DEPLOYMENT_NAME=...`
- `AZURE_OPENAI_API_VERSION=...`
- `AZURE_OPENAI_MODEL_NAME=...`
- `TAVILY_API_KEY=...`
- And all other variables from your local `.env`

---

### Step 5: Restart the App
```bash
az webapp restart --name glaze --resource-group $RG
```

Wait 30-60 seconds for restart.

---

### Step 6: Check Logs
```bash
az webapp log tail --name glaze --resource-group $RG
```

**Look for:**
- ✅ `📥 Installing uv...`
- ✅ `📦 Syncing dependencies with uv...`
- ✅ `🚀 Starting application...`
- ✅ `INFO:     Started server process`
- ✅ `INFO:     Uvicorn running on http://0.0.0.0:XXXX`

**If you see errors:**
- ❌ `ModuleNotFoundError` → Dependencies not installing
- ❌ `Port already in use` → Another process running
- ❌ `Connection refused` → App not starting
- ❌ `FileNotFoundError: startup.sh` → File not deployed

---

### Step 7: Test Health Endpoint
```bash
curl https://glaze.azurewebsites.net/health
```

Should return: `{"status":"healthy"}`

If it fails, app is not running correctly.

---

### Step 8: Check File Structure (via Kudu)

1. Go to Azure Portal → Your Web App → **Advanced Tools (Kudu)** → **Go**
2. Click **Debug console** → **CMD**
3. Navigate to `site/wwwroot`
4. Check:
   - ✅ `startup.sh` exists
   - ✅ `backend/` folder exists
   - ✅ `backend/pyproject.toml` exists
   - ✅ `backend/uv.lock` exists (or will be created)
   - ✅ `dist/` folder exists (frontend build)

---

## 🔥 Common Issues & Quick Fixes

### Issue: "502 Bad Gateway"
**Cause:** App crashed on startup

**Fix:**
1. Check logs for errors
2. Verify all environment variables are set
3. Make sure startup command is set
4. Restart app

---

### Issue: "Oryx still running"
**Cause:** `ENABLE_ORYX_BUILD` not set to `false`

**Fix:**
```bash
az webapp config appsettings set \
  --name glaze \
  --resource-group $RG \
  --settings ENABLE_ORYX_BUILD=false
```

Then restart:
```bash
az webapp restart --name glaze --resource-group $RG
```

---

### Issue: "startup.sh not found"
**Cause:** File not deployed

**Fix:**
1. Check GitHub Actions deployment logs
2. Verify `startup.sh` is in the artifact
3. Redeploy if needed

---

### Issue: "ModuleNotFoundError"
**Cause:** Dependencies not installing

**Fix:**
1. Make sure Oryx is disabled
2. Check logs - should see `uv sync` running
3. Verify `pyproject.toml` is deployed
4. Check if `uv` is installing correctly

---

### Issue: "Frontend not loading"
**Cause:** `ENVIRONMENT` not set to `production` or `dist/` not deployed

**Fix:**
1. Set `ENVIRONMENT=production`
2. Check GitHub Actions build - did frontend build?
3. Verify `dist/` folder exists in deployment
4. Restart app

---

## 🎯 One-Command Fix (if you know your resource group)

```bash
RG=$(az webapp show --name glaze --query resourceGroup -o tsv) && \
az webapp config set --name glaze --resource-group $RG --startup-file "bash startup.sh" && \
az webapp config appsettings set --name glaze --resource-group $RG \
  --settings SCM_DO_BUILD_DURING_DEPLOYMENT=false ENABLE_ORYX_BUILD=false ENVIRONMENT=production && \
az webapp restart --name glaze --resource-group $RG && \
echo "✅ Fixed! Wait 30 seconds, then check: curl https://glaze.azurewebsites.net/health"
```

---

## 📞 Still Not Working?

1. **Run diagnostic:**
   ```bash
   APP_NAME=glaze .github/workflows/diagnose-azure.sh
   ```

2. **Check full logs:**
   ```bash
   az webapp log tail --name glaze --resource-group $RG
   ```

3. **Try manual startup in Kudu:**
   - Azure Portal → Advanced Tools (Kudu) → Debug console → CMD
   - `cd site/wwwroot`
   - `bash startup.sh`
   - This will show errors directly

4. **Verify deployment:**
   - Check GitHub Actions logs
   - Make sure all files are included
   - Check if frontend built successfully

---

## 💡 Pro Tips

- **Always restart after changing settings** - Azure needs a restart to apply changes
- **Check logs immediately after restart** - Errors show up quickly
- **Use Kudu console for debugging** - You can run commands directly
- **Test health endpoint first** - If this works, app is running
- **Set all env vars at once** - Faster than one-by-one

