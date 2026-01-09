# Upload Environment Variables to Azure Web App

Your `.env` file has been converted to JSON format. Here's how to upload it to Azure:

## ✅ Step 1: JSON File Created

The JSON file is ready at: `.github/workflows/azure-env-from-local.json`

## ✅ Step 2: Upload to Azure

### Option A: Using the Upload Script (Easiest)

```bash
# Make sure you're logged into Azure CLI
az login

# Upload environment variables
./.github/workflows/upload-env-to-azure.sh <your-resource-group> glaze
```

Example:
```bash
./.github/workflows/upload-env-to-azure.sh my-resource-group glaze
```

### Option B: Using Azure CLI Directly

```bash
# Convert JSON to Azure CLI format and upload
az webapp config appsettings set \
  --name glaze \
  --resource-group <your-resource-group> \
  --settings @.github/workflows/azure-env-from-local.json

# Restart the app
az webapp restart --name glaze --resource-group <your-resource-group>
```

### Option C: Manual Upload via Azure Portal

1. Open `.github/workflows/azure-env-from-local.json` in a text editor
2. Go to Azure Portal → Your Web App (glaze) → Configuration → Application settings
3. For each key-value pair in the JSON:
   - Click **+ New application setting**
   - Name: the key (e.g., `PINECONE_API_KEY`)
   - Value: the value
   - Click **OK**
4. Click **Save** at the top

## ⚠️ Important Notes

1. **Missing Azure OpenAI Variables**: Your `.env` doesn't have Azure OpenAI variables. You need to add them manually:
   - `AZURE_OPENAI_API_KEY`
   - `AZURE_OPENAI_ENDPOINT`
   - `AZURE_OPENAI_DEPLOYMENT_NAME`
   - `AZURE_OPENAI_API_VERSION=2024-02-15-preview`

2. **ENVIRONMENT**: Already set to `production` in the JSON

3. **LLM_PROVIDER**: Already set to `azure` in the JSON

4. **Local Variables Removed**: Variables like `OLLAMA_BASE_URL`, `HOST`, `PORT` were removed as they're not needed in Azure

## 🔍 Verify Upload

After uploading, verify the variables are set:

```bash
az webapp config appsettings list \
  --name glaze \
  --resource-group <your-resource-group> \
  --output table
```

## 🚀 After Upload

1. The app will restart automatically
2. Check logs: `az webapp log tail --name glaze --resource-group <your-rg>`
3. Test: `curl https://glaze.azurewebsites.net/health`

## 📝 Add Missing Azure OpenAI Variables

If you're using Azure OpenAI, add these to Azure Portal:

```bash
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment
AZURE_OPENAI_API_VERSION=2024-02-15-preview
```

Or add them to the JSON file and re-upload.


