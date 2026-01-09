# Configuring Azure Web App Startup Command

After deploying your code via GitHub Actions, you need to configure Azure Web App to run uvicorn.

## Option 1: Azure Portal (Easiest)

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to your Web App (glaze)
3. Go to **Configuration** > **General settings**
4. Under **Startup Command**, enter:
   ```bash
   bash startup.sh
   ```
5. Click **Save**
6. The app will restart automatically

## Option 2: Azure CLI (One-time setup)

Run this command once to configure the startup command:

```bash
az webapp config set \
  --name glaze \
  --startup-file "bash startup.sh" \
  --resource-group <your-resource-group-name>
```

To find your resource group:
```bash
az webapp show --name glaze --query resourceGroup -o tsv
```

## Option 3: Add to GitHub Actions Workflow

If you want to automate this, you can add a step to the workflow. However, this requires additional Azure credentials.

Add this step after the deploy step in `.github/workflows/azure-deploy.yml`:

```yaml
- name: 'Configure startup command'
  uses: azure/login@v1
  with:
    creds: ${{ secrets.AZURE_CREDENTIALS }}
  
- name: 'Set startup command'
  uses: azure/CLI@v1
  with:
    inlineScript: |
      az webapp config set \
        --name glaze \
        --startup-file "bash startup.sh" \
        --resource-group <your-resource-group>
```

**Note**: This requires creating an Azure Service Principal and adding it as a GitHub secret.

## What the startup.sh does

The `startup.sh` script runs:
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

This starts your FastAPI application using uvicorn. Azure automatically sets the `PORT` environment variable.

## Verify it's working

After setting the startup command:

1. Check logs:
   ```bash
   az webapp log tail --name glaze --resource-group <your-rg>
   ```

2. You should see:
   ```
   INFO:     Started server process
   INFO:     Waiting for application startup.
   INFO:     Application startup complete.
   INFO:     Uvicorn running on http://0.0.0.0:8000
   ```

3. Test the endpoint:
   ```bash
   curl https://glaze.azurewebsites.net/health
   ```

## Troubleshooting

**App won't start:**
- Check that `startup.sh` is in the root of your deployed code (in `backend/` directory)
- Verify the startup command is set correctly
- Check logs for errors

**Port binding errors:**
- Azure sets `PORT` automatically - don't hardcode it
- Use `${PORT:-8000}` as fallback

**Module not found:**
- Ensure `requirements.txt` includes all dependencies
- Check that Oryx build completed successfully (check deployment logs)


