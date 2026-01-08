# Azure Web App Deployment Guide

This guide explains how to deploy the Personal AI Assistant backend to Azure Web App.

## Prerequisites

1. Azure account with an active subscription
2. Azure CLI installed (`az` command)
3. Python 3.8+ installed locally
4. All required API keys and credentials

## Step 1: Create Azure Web App

### Option A: Using Azure Portal

1. Go to [Azure Portal](https://portal.azure.com)
2. Click "Create a resource" > "Web App"
3. Fill in the details:
   - **Name**: Your app name (e.g., `personal-ai-assistant`)
   - **Runtime stack**: Python 3.11 or 3.12
   - **Operating System**: Linux
   - **Region**: Choose closest to you
   - **App Service Plan**: Create new or use existing
4. Click "Review + create" then "Create"

### Option B: Using Azure CLI

```bash
# Login to Azure
az login

# Create resource group (if not exists)
az group create --name personal-ai-rg --location eastus

# Create App Service Plan
az appservice plan create \
  --name personal-ai-plan \
  --resource-group personal-ai-rg \
  --sku B1 \
  --is-linux

# Create Web App
az webapp create \
  --name personal-ai-assistant \
  --resource-group personal-ai-rg \
  --plan personal-ai-plan \
  --runtime "PYTHON|3.11"
```

## Step 2: Configure Environment Variables

Set all required environment variables in Azure Portal:

1. Go to your Web App > Configuration > Application settings
2. Add the following environment variables:

### Required Variables

```bash
# Pinecone
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=your_index_name

# LLM Provider (choose one)
LLM_PROVIDER=azure  # or "ollama" for local

# Azure OpenAI (if LLM_PROVIDER=azure)
AZURE_OPENAI_API_KEY=your_azure_openai_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=your-deployment-name
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Supabase (if using)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_key
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key

# Web Search (optional)
TAVILY_API_KEY=your_tavily_key

# App Settings
PORT=8000  # Azure sets this automatically, but good to have
ENVIRONMENT=production
```

### Using Azure CLI

```bash
az webapp config appsettings set \
  --resource-group personal-ai-rg \
  --name personal-ai-assistant \
  --settings \
    PINECONE_API_KEY="your_key" \
    PINECONE_INDEX_NAME="your_index" \
    LLM_PROVIDER="azure" \
    AZURE_OPENAI_API_KEY="your_key" \
    AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/" \
    AZURE_OPENAI_DEPLOYMENT_NAME="your-deployment"
```

## Step 3: Package and Deploy

### Option A: Using the Deployment Script

```bash
cd backend
./deploy_to_azure.sh

# Deploy using Azure CLI
az webapp deployment source config-zip \
  --resource-group personal-ai-rg \
  --name personal-ai-assistant \
  --src azure_deploy.zip
```

### Option B: Manual Deployment

1. Create a zip file with:
   - `app/` directory (all Python code)
   - `main.py`
   - `requirements.txt`
   - `startup.sh`
   - `.deployment`

2. Deploy via Azure Portal:
   - Go to Deployment Center > Local Git/FTPS credentials
   - Or use "Zip Deploy" option

3. Or use Azure CLI:
```bash
az webapp deployment source config-zip \
  --resource-group <your-resource-group> \
  --name <your-app-name> \
  --src <path-to-zip-file>
```

## Step 4: Configure Startup Command

Azure Web App needs to know how to start your application. The `startup.sh` script handles this, but you may need to configure it:

1. Go to Azure Portal > Your Web App > Configuration > General settings
2. Set **Startup Command** to:
   ```bash
   bash startup.sh
   ```

Or using Azure CLI:
```bash
az webapp config set \
  --resource-group personal-ai-rg \
  --name personal-ai-assistant \
  --startup-file "bash startup.sh"
```

## Step 5: Verify Deployment

1. Check logs:
```bash
az webapp log tail \
  --resource-group personal-ai-rg \
  --name personal-ai-assistant
```

2. Test the health endpoint:
```bash
curl https://your-app-name.azurewebsites.net/health
```

3. Check application logs in Azure Portal:
   - Go to Monitoring > Log stream

## Troubleshooting

### Common Issues

1. **Module not found errors**
   - Check `requirements.txt` includes all dependencies
   - Verify Python version matches (3.11 or 3.12)

2. **Application won't start**
   - Check startup command is set correctly
   - Verify `startup.sh` is executable
   - Check logs for errors

3. **Environment variables not loading**
   - Verify variables are set in Configuration > Application settings
   - Restart the app after setting variables

4. **Port binding errors**
   - Azure sets `PORT` environment variable automatically
   - Make sure your app uses `os.environ.get('PORT', 8000)`

### Viewing Logs

```bash
# Stream logs
az webapp log tail --resource-group <rg> --name <app-name>

# Download logs
az webapp log download --resource-group <rg> --name <app-name>
```

## Continuous Deployment

### Option 1: GitHub Actions (Recommended)

A GitHub Actions workflow is already configured at `.github/workflows/azure-deploy.yml`.

**Setup Steps:**

1. **Get Azure Publish Profile**:
   - Go to Azure Portal > Your Web App > Get publish profile
   - Download the `.PublishSettings` file

2. **Add GitHub Secret**:
   - Go to your GitHub repository > Settings > Secrets and variables > Actions
   - Click "New repository secret"
   - Name: `AZURE_WEBAPP_PUBLISH_PROFILE`
   - Value: Copy the entire contents of the `.PublishSettings` file

3. **Update App Name** (if needed):
   - Edit `.github/workflows/azure-deploy.yml`
   - Change `app-name: 'glaze'` to your Azure Web App name

4. **Push to main branch**:
   - The workflow will automatically trigger and deploy

The workflow will:
- Build and validate the application
- Deploy to Azure Web App automatically
- Use Oryx for dependency installation on Azure

### Option 2: Azure DevOps

Use Azure Pipelines with the Azure Web App deployment task.

## Cost Optimization

- Use **B1** tier for development/testing (~$13/month)
- Use **S1** tier for production (~$70/month)
- Consider **Consumption Plan** for serverless (pay per use)

## Security Best Practices

1. Never commit `.env` files or API keys
2. Use Azure Key Vault for sensitive credentials
3. Enable HTTPS only in Azure Portal
4. Configure CORS properly
5. Use managed identity for Azure services when possible

## Next Steps

- Set up custom domain
- Configure SSL certificate
- Set up monitoring and alerts
- Configure auto-scaling if needed

