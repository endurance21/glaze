# Next Steps After Setting Up Azure Credentials

You've set up the publish profile secret. Here's what to do next:

## ✅ Step 1: Verify Your Workflow

Make sure your workflow file (`.github/workflows/azure-deploy.yml`) has:
- Correct app name: `app-name: 'glaze'` (or your actual app name)
- Publish profile secret: `publish-profile: ${{ secrets.AZURE_WEBAPP_PUBLISH_PROFILE }}`

## ✅ Step 2: Set Environment Variables in Azure Portal

Your app needs these environment variables to run. Set them in Azure Portal:

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to your Web App (glaze)
3. Go to **Configuration** → **Application settings**
4. Click **+ New application setting** for each variable:

### Required Variables:

```bash
# App Environment
ENVIRONMENT=production

# LLM Provider (choose one)
LLM_PROVIDER=azure

# Azure OpenAI (if using Azure)
AZURE_OPENAI_API_KEY=your_azure_openai_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=your-deployment-name
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Pinecone
PINECONE_API_KEY=your_pinecone_key
PINECONE_INDEX_NAME=your_index_name

# Supabase (if using)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_key
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key

# Web Search (optional)
TAVILY_API_KEY=your_tavily_key
```

5. Click **Save** after adding all variables
6. Azure will restart your app automatically

## ✅ Step 3: Configure Startup Command

This is **CRITICAL** - without this, your app won't start:

1. In Azure Portal, go to your Web App → **Configuration** → **General settings**
2. Under **Startup Command**, enter:
   ```bash
   bash startup.sh
   ```
3. Click **Save**
4. The app will restart

**Alternative (Azure CLI):**
```bash
az webapp config set \
  --name glaze \
  --startup-file "bash startup.sh" \
  --resource-group <your-resource-group>
```

## ✅ Step 4: Trigger the Deployment

You can deploy in two ways:

### Option A: Push to Main Branch
```bash
git add .
git commit -m "Deploy to Azure"
git push origin main
```

The workflow will automatically trigger and deploy.

### Option B: Manual Trigger
1. Go to GitHub → Your repository → **Actions** tab
2. Select **Build and deploy Python app to Azure Web App - glaze**
3. Click **Run workflow** → **Run workflow**

## ✅ Step 5: Monitor the Deployment

1. **GitHub Actions**:
   - Go to **Actions** tab in your repository
   - Click on the running workflow
   - Watch the build and deploy steps

2. **Azure Portal**:
   - Go to your Web App → **Deployment Center**
   - See deployment status and logs

3. **Check Logs**:
   ```bash
   az webapp log tail --name glaze --resource-group <your-rg>
   ```

## ✅ Step 6: Verify It's Working

1. **Test Health Endpoint**:
   ```bash
   curl https://glaze.azurewebsites.net/health
   ```
   Should return: `{"status":"healthy"}`

2. **Test Frontend**:
   - Open `https://glaze.azurewebsites.net` in your browser
   - You should see your React app

3. **Check Application Logs**:
   - Azure Portal → Your Web App → **Log stream**
   - You should see uvicorn starting up

## 🐛 Troubleshooting

### App won't start
- ✅ Check startup command is set: `bash startup.sh`
- ✅ Check environment variables are set
- ✅ Check logs: Azure Portal → Log stream

### Frontend not loading
- ✅ Verify `ENVIRONMENT=production` is set
- ✅ Check that `dist/` folder was deployed (check deployment logs)
- ✅ Verify frontend build succeeded in GitHub Actions

### API errors
- ✅ Check all API keys are set correctly
- ✅ Verify Azure OpenAI endpoint and deployment name
- ✅ Check Pinecone API key and index name

### Deployment fails
- ✅ Check GitHub Actions logs for errors
- ✅ Verify publish profile secret is correct
- ✅ Make sure app name matches: `glaze`

## 📝 Quick Checklist

Before deploying, make sure:
- [ ] Publish profile secret is set in GitHub
- [ ] Environment variables are set in Azure Portal
- [ ] Startup command is configured: `bash startup.sh`
- [ ] `ENVIRONMENT=production` is set
- [ ] All API keys are configured
- [ ] Workflow file has correct app name

## 🎉 You're Ready!

Once you've completed these steps, push to main or manually trigger the workflow. Your app will be deployed automatically!

