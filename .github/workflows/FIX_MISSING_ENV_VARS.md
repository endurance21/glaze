# Fix: Missing Environment Variables Error

## Error Message
```
pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
pinecone_api_key
  Field required
```

## Problem
Your app is crashing because required environment variables are not set in Azure Portal.

## Solution: Set Environment Variables

### Quick Fix via Azure Portal

1. **Go to Azure Portal**: https://portal.azure.com
2. **Navigate to your Web App**: Find "glaze" in your resources
3. **Go to Configuration**: Left sidebar → **Configuration** → **Application settings**
4. **Add these REQUIRED variables** (click **+ New application setting** for each):

#### Critical Required Variables:

```bash
PINECONE_API_KEY=your_actual_pinecone_key
PINECONE_INDEX_NAME=your_actual_index_name
ENVIRONMENT=production
LLM_PROVIDER=azure
AZURE_OPENAI_API_KEY=your_actual_azure_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=your_deployment_name
```

5. **Click Save** at the top
6. **App will restart automatically**

### Quick Fix via Azure CLI

```bash
az webapp config appsettings set \
  --name glaze \
  --resource-group <your-resource-group> \
  --settings \
    PINECONE_API_KEY="your_key" \
    PINECONE_INDEX_NAME="your_index" \
    ENVIRONMENT="production" \
    LLM_PROVIDER="azure" \
    AZURE_OPENAI_API_KEY="your_key" \
    AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/" \
    AZURE_OPENAI_DEPLOYMENT_NAME="your_deployment"
```

### Using the JSON File

1. Edit `.github/workflows/azure-env-variables.json` with your actual values
2. Run the script:
```bash
./.github/workflows/set-azure-env-variables.sh <resource-group> glaze
```

## Verify It's Fixed

After setting the variables:

1. **Check logs**:
   ```bash
   az webapp log tail --name glaze --resource-group <your-rg>
   ```

2. **Test health endpoint**:
   ```bash
   curl https://glaze.azurewebsites.net/health
   ```
   Should return: `{"status":"healthy"}`

3. **If still failing**, check:
   - All variables are set correctly (no typos)
   - Values don't have extra quotes
   - Clicked "Save" in Azure Portal

## Required Variables Checklist

Make sure ALL of these are set:

- [ ] `PINECONE_API_KEY` ⚠️ **REQUIRED**
- [ ] `PINECONE_INDEX_NAME` ⚠️ **REQUIRED**
- [ ] `ENVIRONMENT=production` ⚠️ **REQUIRED**
- [ ] `LLM_PROVIDER=azure` (or `ollama`)
- [ ] `AZURE_OPENAI_API_KEY` (if using Azure)
- [ ] `AZURE_OPENAI_ENDPOINT` (if using Azure)
- [ ] `AZURE_OPENAI_DEPLOYMENT_NAME` (if using Azure)
- [ ] `SUPABASE_URL` (if using Supabase)
- [ ] `SUPABASE_KEY` (if using Supabase)
- [ ] `TAVILY_API_KEY` (optional)

## After Fixing

Once variables are set, the app should start successfully. You'll see in logs:
```
INFO:     Started server process
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:XXXX
```


