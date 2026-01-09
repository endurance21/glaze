# Troubleshooting: App Running But Can't Access

## Quick Checks

### 1. Verify Startup Command is Set ✅

**Azure Portal:**
- Go to your Web App → **Configuration** → **General settings**
- Check **Startup Command** is set to: `bash startup.sh`
- If not set, add it and click **Save**

**Azure CLI:**
```bash
az webapp config show --name glaze --resource-group <your-rg> --query linuxFxVersion
```
Should show something like: `"bash startup.sh"`

### 2. Check App Logs 🔍

**Azure Portal:**
- Go to **Log stream** (under Monitoring)
- Look for errors or startup messages

**Azure CLI:**
```bash
az webapp log tail --name glaze --resource-group <your-rg>
```

**What to look for:**
- ✅ `INFO:     Started server process`
- ✅ `INFO:     Uvicorn running on http://0.0.0.0:XXXX`
- ❌ Any Python errors or import failures
- ❌ Port binding errors

### 3. Verify App is Actually Running 🚀

**Check App Status:**
```bash
az webapp show --name glaze --resource-group <your-rg} --query state
```
Should return: `"Running"`

**Restart the App:**
```bash
az webapp restart --name glaze --resource-group <your-rg}
```

### 4. Check the Correct URL 🌐

Your app should be accessible at:
- `https://glaze.azurewebsites.net`
- `https://glaze.azurewebsites.net/health` (health check)

**NOT:**
- `http://glaze.azurewebsites.net` (use HTTPS)
- `http://localhost:8000` (only works locally)

### 5. Verify Startup Script Location 📁

The `startup.sh` file must be in the root of your deployed code. Check:

**Azure Portal:**
- Go to **Advanced Tools (Kudu)** → **Debug console** → **CMD**
- Navigate to `site/wwwroot`
- Check if `startup.sh` exists
- Check if `backend/` folder exists

**If startup.sh is missing:**
- The deployment might not have included it
- Check GitHub Actions logs to see what was deployed

### 6. Check Environment Variables 🔑

Make sure these are set:
- `ENVIRONMENT=production` (critical for serving frontend)
- `PORT` (Azure sets this automatically, don't override)

**Verify:**
```bash
az webapp config appsettings list --name glaze --resource-group <your-rg>
```

### 7. Test Health Endpoint 🏥

```bash
curl https://glaze.azurewebsites.net/health
```

Should return: `{"status":"healthy"}`

If this fails, the app isn't running correctly.

## Common Issues & Fixes

### Issue: "502 Bad Gateway" or "Application Error"

**Cause:** App crashed on startup

**Fix:**
1. Check logs for errors
2. Verify all environment variables are set
3. Check if dependencies installed correctly
4. Verify startup command is correct

### Issue: "404 Not Found"

**Cause:** App running but routes not configured

**Fix:**
1. Check if `ENVIRONMENT=production` is set
2. Verify `dist/` folder was deployed (for frontend)
3. Check startup logs for any errors

### Issue: "Connection Refused"

**Cause:** App not listening on correct port/host

**Fix:**
1. Verify startup command: `bash startup.sh`
2. Check startup.sh uses: `--host 0.0.0.0 --port ${PORT:-8000}`
3. Azure sets PORT automatically - don't hardcode it

### Issue: Frontend Not Loading

**Cause:** Frontend not built or not deployed

**Fix:**
1. Check GitHub Actions build logs - did frontend build succeed?
2. Verify `dist/` folder exists in deployment
3. Check `ENVIRONMENT=production` is set
4. Verify backend/main.py serves static files in production mode

## Debug Steps

### Step 1: Check Logs
```bash
az webapp log tail --name glaze --resource-group <your-rg>
```

### Step 2: Verify Startup Command
```bash
az webapp config show --name glaze --resource-group <your-rg} --query linuxFxVersion
```

### Step 3: Check File Structure
Use Kudu console:
- Azure Portal → Advanced Tools (Kudu) → Debug console → CMD
- Navigate to `site/wwwroot`
- List files: `dir` or `ls`

### Step 4: Test Manually
In Kudu console, try:
```bash
cd site/wwwroot
bash startup.sh
```

This will show any errors directly.

### Step 5: Check Environment Variables
```bash
az webapp config appsettings list --name glaze --resource-group <your-rg} --output table
```

## Quick Fixes

### Fix 1: Restart App
```bash
az webapp restart --name glaze --resource-group <your-rg}
```

### Fix 2: Re-set Startup Command
```bash
az webapp config set \
  --name glaze \
  --startup-file "bash startup.sh" \
  --resource-group <your-rg}
```

### Fix 3: Check and Fix Port Binding
Make sure startup.sh uses `${PORT}` not a hardcoded port:
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

### Fix 4: Verify Deployment
Check GitHub Actions logs to ensure:
- Frontend built successfully (`dist/` folder created)
- Backend code deployed (`backend/` folder exists)
- `startup.sh` included in deployment

## Still Not Working?

1. **Check Azure Service Health**: Azure Portal → Service Health
2. **Review Deployment Logs**: Azure Portal → Deployment Center
3. **Check Application Insights**: If enabled, check for errors
4. **Verify Resource Group**: Make sure you're checking the right app
5. **Try Different Browser**: Clear cache and try incognito mode

## Get Help

If still stuck, gather this info:
- App name: `glaze`
- Resource group: `<your-rg>`
- Error message from logs
- Output of: `az webapp config show --name glaze --resource-group <your-rg>`


