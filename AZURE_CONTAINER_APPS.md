# Azure Container Apps Deployment Guide

This guide covers deploying the Personal AI Assistant to Azure Container Apps.

## Prerequisites

- Azure CLI installed and logged in
- Docker installed (for local testing)
- Azure Container Apps extension for Azure CLI

## Quick Start

### 1. Build and Push Docker Image

```bash
# Login to Azure Container Registry (or use Docker Hub)
az acr login --name <your-registry-name>

# Build the image
docker build -t <your-registry-name>.azurecr.io/personal-ai-assistant:latest .

# Push to registry
docker push <your-registry-name>.azurecr.io/personal-ai-assistant:latest
```

### 2. Create Container App Environment

```bash
# Create resource group
az group create --name personal-ai-rg --location eastus

# Create Container Apps environment
az containerapp env create \
  --name personal-ai-env \
  --resource-group personal-ai-rg \
  --location eastus
```

### 3. Create Container App

```bash
az containerapp create \
  --name personal-ai-assistant \
  --resource-group personal-ai-rg \
  --environment personal-ai-env \
  --image <your-registry-name>.azurecr.io/personal-ai-assistant:latest \
  --registry-server <your-registry-name>.azurecr.io \
  --target-port 8000 \
  --ingress external \
  --min-replicas 1 \
  --max-replicas 3 \
  --cpu 1.0 \
  --memory 2.0Gi \
  --env-vars \
    ENVIRONMENT=production \
    LLM_PROVIDER=azure \
    PINECONE_API_KEY=<your-key> \
    AZURE_OPENAI_API_KEY=<your-key> \
    AZURE_OPENAI_ENDPOINT=<your-endpoint> \
    AZURE_OPENAI_DEPLOYMENT_NAME=<your-deployment> \
    AZURE_OPENAI_API_VERSION=2024-02-15-preview \
    AZURE_OPENAI_MODEL_NAME=gpt-4 \
    TAVILY_API_KEY=<your-key> \
    SUPABASE_URL=<your-url> \
    SUPABASE_KEY=<your-key> \
    SUPABASE_SERVICE_ROLE_KEY=<your-key>
```

## Environment Variables

Set these in Azure Container Apps:

### Required (Must be set for app to start)
- `ENVIRONMENT=production` - Enables production mode
- `PINECONE_API_KEY` - Pinecone API key (required - app will fail to start without this)
- `LLM_PROVIDER=azure` - Use Azure OpenAI (or `ollama` for local)
- `AZURE_OPENAI_API_KEY` - Azure OpenAI API key (required if LLM_PROVIDER=azure)
- `AZURE_OPENAI_ENDPOINT` - Azure OpenAI endpoint (required if LLM_PROVIDER=azure)
- `AZURE_OPENAI_DEPLOYMENT_NAME` - Deployment name (required if LLM_PROVIDER=azure)
- `AZURE_OPENAI_API_VERSION` - API version (default: 2024-02-15-preview)
- `AZURE_OPENAI_MODEL_NAME` - Model name (e.g., gpt-4, gpt-35-turbo)
- `SUPABASE_URL` - Supabase project URL (required for auth and database)
- `SUPABASE_KEY` - Supabase anon key (required for auth and database)
- `SUPABASE_SERVICE_ROLE_KEY` - Supabase service role key (required for database operations)

### Optional
- `PORT` - Port (default: 8000, Azure sets this automatically)
- `CORS_ORIGINS` - CORS origins (default: *)
- `PINECONE_INDEX_NAME` - Pinecone index name (default: rag-oss)
- `PINECONE_NAMESPACE` - Pinecone namespace
- `TAVILY_API_KEY` - Tavily search API key (optional - web search won't work without it)
- `OLLAMA_BASE_URL` - Ollama URL (if using Ollama)
- `OLLAMA_MODEL` - Ollama model name
- `GA_MEASUREMENT_ID` - Google Analytics Measurement ID (optional)

## Using Azure Container Registry (ACR)

### Create ACR

```bash
az acr create \
  --resource-group personal-ai-rg \
  --name <your-registry-name> \
  --sku Basic \
  --admin-enabled true
```

### Build and Push

```bash
# Get login credentials
ACR_NAME=<your-registry-name>
az acr login --name $ACR_NAME

# Build
az acr build --registry $ACR_NAME --image personal-ai-assistant:latest .

# Or use Docker
docker build -t $ACR_NAME.azurecr.io/personal-ai-assistant:latest .
docker push $ACR_NAME.azurecr.io/personal-ai-assistant:latest
```

### Grant Container App Access

```bash
# Get ACR credentials
ACR_USERNAME=$(az acr credential show --name $ACR_NAME --query username -o tsv)
ACR_PASSWORD=$(az acr credential show --name $ACR_NAME --query passwords[0].value -o tsv)

# Create Container App with registry credentials
az containerapp create \
  --name personal-ai-assistant \
  --resource-group personal-ai-rg \
  --environment personal-ai-env \
  --image $ACR_NAME.azurecr.io/personal-ai-assistant:latest \
  --registry-server $ACR_NAME.azurecr.io \
  --registry-username $ACR_USERNAME \
  --registry-password $ACR_PASSWORD \
  # ... rest of config
```

## Continuous Deployment with GitHub Actions

Create `.github/workflows/azure-container-apps.yml`:

```yaml
name: Deploy to Azure Container Apps

on:
  push:
    branches: [main]
  workflow_dispatch:

env:
  AZURE_CONTAINER_REGISTRY: <your-registry-name>
  CONTAINER_APP_NAME: personal-ai-assistant
  RESOURCE_GROUP: personal-ai-rg
  CONTAINER_APP_ENV: personal-ai-env

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Azure Login
        uses: azure/login@v1
        with:
          creds: ${{ secrets.AZURE_CREDENTIALS }}

      - name: Build and push image
        run: |
          az acr build \
            --registry ${{ env.AZURE_CONTAINER_REGISTRY }} \
            --image ${{ env.CONTAINER_APP_NAME }}:${{ github.sha }} \
            --image ${{ env.CONTAINER_APP_NAME }}:latest \
            .

      - name: Deploy to Container App
        run: |
          az containerapp update \
            --name ${{ env.CONTAINER_APP_NAME }} \
            --resource-group ${{ env.RESOURCE_GROUP }} \
            --image ${{ env.AZURE_CONTAINER_REGISTRY }}.azurecr.io/${{ env.CONTAINER_APP_NAME }}:${{ github.sha }}
```

## Scaling

Container Apps auto-scales based on:
- HTTP requests
- CPU/Memory usage
- Custom metrics

Configure in Azure Portal or CLI:

```bash
az containerapp update \
  --name personal-ai-assistant \
  --resource-group personal-ai-rg \
  --min-replicas 1 \
  --max-replicas 10 \
  --cpu 2.0 \
  --memory 4.0Gi
```

## Health Checks

The Dockerfile includes a health check endpoint at `/health`. Container Apps will use this automatically.

Test manually:
```bash
curl https://<your-app-url>/health
```

## Persistent Storage

For PDF storage, you can use:
1. **Azure Files** - Mount as volume
2. **Azure Blob Storage** - Access via API
3. **Supabase Storage** - Already integrated

Example with Azure Files:

```bash
az containerapp update \
  --name personal-ai-assistant \
  --resource-group personal-ai-rg \
  --set-env-vars RESOURCES_STORAGE_TYPE=azure_files \
  --set-env-vars AZURE_STORAGE_ACCOUNT=<account-name> \
  --set-env-vars AZURE_STORAGE_KEY=<key>
```

## Monitoring

View logs:
```bash
az containerapp logs show \
  --name personal-ai-assistant \
  --resource-group personal-ai-rg \
  --follow
```

View metrics in Azure Portal:
- Go to Container App → Monitoring
- View requests, errors, latency, etc.

## Troubleshooting

### Container won't start
- Check logs: `az containerapp logs show ...`
- Verify environment variables are set
- Check image exists in registry
- Verify health check endpoint works

### Package import errors
- Verify `requirements.txt` has all packages
- Check Dockerfile installs packages correctly
- Rebuild image with `--no-cache`

### Frontend not loading
- Verify `ENVIRONMENT=production` is set
- Check `dist/` folder exists in image
- Verify FastAPI serves static files correctly

### Database connection errors
- Verify Supabase credentials
- Check network connectivity
- Verify database is accessible from Azure

## Cost Optimization

- Use **Consumption plan** for low traffic
- Set `min-replicas=0` to scale to zero
- Use smaller CPU/memory for dev environments
- Enable auto-scaling to handle traffic spikes

## Next Steps

1. Set up CI/CD pipeline
2. Configure custom domain
3. Set up monitoring alerts
4. Configure backup strategy for PDFs
5. Set up staging environment

