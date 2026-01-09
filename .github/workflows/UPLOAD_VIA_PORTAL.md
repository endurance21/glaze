# Upload Environment Variables via Azure Portal (No CLI Needed)

Since you don't have Azure CLI, here's how to upload the environment variables using Azure Portal:

## Step 1: Open the JSON File

Open this file in a text editor:
- `.github/workflows/azure-env-from-local.json`

## Step 2: Go to Azure Portal

1. Go to [Azure Portal](https://portal.azure.com)
2. Sign in with your Azure account
3. Search for your Web App: **glaze**
4. Click on it to open

## Step 3: Navigate to Configuration

1. In the left sidebar, click **Configuration**
2. Click on **Application settings** tab
3. You'll see a list of existing settings (if any)

## Step 4: Add Environment Variables

For each key-value pair in the JSON file:

1. Click **+ New application setting** button
2. **Name**: Copy the key from JSON (e.g., `PINECONE_API_KEY`)
3. **Value**: Copy the value from JSON (e.g., `pcsk_8oMnJ_...`)
4. Click **OK**

### Quick Copy-Paste Guide

Here are the variables from your JSON file. Copy each one:

#### Required Variables (Add these first):

```
Name: PINECONE_API_KEY
Value: pcsk_8oMnJ_He9VbV4L7hcvWczc7diMufkWRNvi1tZQJR4EnSiy5wK8NEbocw5mkknpHUwMQV6

Name: PINECONE_INDEX_NAME
Value: rag-oss

Name: PINECONE_NAMESPACE
Value: rag-pdf

Name: PINECONE_HOST
Value: https://rag-oss-umbqjfi.svc.aped-4627-b74a.pinecone.io

Name: TAVILY_API_KEY
Value: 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

Name: SUPABASE_URL
Value: https://npzdiqmgjjhgfspqobgt.supabase.co

Name: SUPABASE_KEY
Value: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im5wemRpcW1nampoZ2ZzcHFvYmd0Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjQ1NzM2MzUsImV4cCI6MjA4MDE0OTYzNX0.Mr1LYQoyRKhd_ij1v0bAi1clNw06JsyhqePek7x_qR4

Name: ENVIRONMENT
Value: production

Name: LLM_PROVIDER
Value: azure
```

#### Optional Variables (Add if needed):

```
Name: LANGSMITH_TRACING
Value: true

Name: LANGSMITH_ENDPOINT
Value: https://api.smith.langchain.com

Name: LANGSMITH_API_KEY
Value: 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

Name: LANGSMITH_PROJECT
Value: pr-clear-peripheral-74

Name: OLLAMA_TEMPERATURE
Value: 0.7

Name: OLLAMA_EMBEDDING_MODEL
Value: llama3.1

Name: OLLAMA_MODEL
Value: llama3.2:1b

Name: CHUNK_SIZE
Value: 1000

Name: CHUNK_OVERLAP
Value: 200

Name: TOP_K_RETRIEVAL
Value: 4

Name: SIMILARITY_THRESHOLD
Value: 0.7

Name: MAX_ITERATIONS
Value: 10

Name: ENABLE_SELF_CORRECTION
Value: true

Name: ENABLE_WEB_SEARCH
Value: true

Name: DEBUG
Value: false

Name: LOG_LEVEL
Value: INFO

Name: MAX_CONCURRENT_REQUESTS
Value: 10

Name: REQUEST_TIMEOUT
Value: 300

Name: ENABLE_CACHING
Value: true

Name: CACHE_TTL
Value: 3600

Name: RATE_LIMIT_PER_MINUTE
Value: 60

Name: TEMP_UPLOAD_DIR
Value: temp_uploads

Name: MAX_FILE_SIZE_MB
Value: 50

Name: ENABLE_METRICS
Value: true

Name: ENABLE_TRACING
Value: true

Name: GA_MEASUREMENT_ID
Value: G-4Z7J8QLF9J
```

## Step 5: Add Azure OpenAI Variables (If Using Azure)

You also need to add these manually (they're not in your .env file):

```
Name: AZURE_OPENAI_API_KEY
Value: your_azure_openai_key_here

Name: AZURE_OPENAI_ENDPOINT
Value: https://your-resource.openai.azure.com/

Name: AZURE_OPENAI_DEPLOYMENT_NAME
Value: your_deployment_name_here

Name: AZURE_OPENAI_API_VERSION
Value: 2024-02-15-preview
```

## Step 6: Save and Restart

1. After adding all variables, click **Save** at the top
2. Azure will show a confirmation dialog - click **Continue**
3. The app will restart automatically with the new variables

## Step 7: Verify

1. Wait 1-2 minutes for the app to restart
2. Go to **Log stream** (under Monitoring) to see if it starts successfully
3. Test: Open `https://glaze.azurewebsites.net/health` in your browser
   - Should return: `{"status":"healthy"}`

## Tips

- **Bulk Add**: You can add multiple variables before clicking Save
- **Edit Later**: Click on any variable to edit it
- **Delete**: Click the checkbox next to a variable and click **Delete**
- **Search**: Use Ctrl+F (Cmd+F on Mac) to search for a variable name

## Troubleshooting

**If variables don't appear:**
- Make sure you clicked **Save** at the top
- Check that you're in the **Application settings** tab (not Connection strings)

**If app still crashes:**
- Check **Log stream** for errors
- Verify all required variables are set (especially `PINECONE_API_KEY`)
- Make sure `ENVIRONMENT=production` is set


