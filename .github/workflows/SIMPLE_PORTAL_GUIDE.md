# Simple Guide: Upload Environment Variables via Azure Portal (No CLI Needed)

You don't need Azure CLI! Everything can be done through the web browser.

## Step-by-Step Instructions

### Step 1: Open Azure Portal
1. Open your web browser
2. Go to: **https://portal.azure.com**
3. Sign in with your Azure account

### Step 2: Find Your Web App
1. In the search bar at the top, type: **glaze**
2. Click on your Web App when it appears

### Step 3: Open Configuration
1. In the left menu, click **Configuration**
2. Click the **Application settings** tab (should be selected by default)

### Step 4: Add Variables (One by One)

For each variable below, do this:
1. Click the **+ New application setting** button
2. In the **Name** field: Copy the variable name (left side)
3. In the **Value** field: Copy the variable value (right side)
4. Click **OK**

### Step 5: Save Everything
1. After adding all variables, click **Save** button at the top
2. Click **Continue** in the popup
3. Wait 1-2 minutes for the app to restart

## Variables to Add (Copy-Paste Ready)

Open `.github/workflows/ENV_VARIABLES_LIST.txt` in a text editor and copy each line.

Or use this quick list of the most important ones:

### Critical Variables (Add These First):

**1. PINECONE_API_KEY**
- Name: `PINECONE_API_KEY`
- Value: `pcsk_8oMnJ_He9VbV4L7hcvWczc7diMufkWRNvi1tZQJR4EnSiy5wK8NEbocw5mkknpHUwMQV6`

**2. PINECONE_INDEX_NAME**
- Name: `PINECONE_INDEX_NAME`
- Value: `rag-oss`

**3. ENVIRONMENT**
- Name: `ENVIRONMENT`
- Value: `production`

**4. LLM_PROVIDER**
- Name: `LLM_PROVIDER`
- Value: `azure`

**5. TAVILY_API_KEY**
- Name: `TAVILY_API_KEY`
- Value: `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`

**6. SUPABASE_URL**
- Name: `SUPABASE_URL`
- Value: `https://npzdiqmgjjhgfspqobgt.supabase.co`

**7. SUPABASE_KEY**
- Name: `SUPABASE_KEY`
- Value: `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im5wemRpcW1nampoZ2ZzcHFvYmd0Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NjQ1NzM2MzUsImV4cCI6MjA4MDE0OTYzNX0.Mr1LYQoyRKhd_ij1v0bAi1clNw06JsyhqePek7x_qR4`

### Add Azure OpenAI Variables (If You Have Them):

**8. AZURE_OPENAI_API_KEY**
- Name: `AZURE_OPENAI_API_KEY`
- Value: `your_azure_openai_key_here`

**9. AZURE_OPENAI_ENDPOINT**
- Name: `AZURE_OPENAI_ENDPOINT`
- Value: `https://your-resource.openai.azure.com/`

**10. AZURE_OPENAI_DEPLOYMENT_NAME**
- Name: `AZURE_OPENAI_DEPLOYMENT_NAME`
- Value: `your_deployment_name_here`

**11. AZURE_OPENAI_API_VERSION**
- Name: `AZURE_OPENAI_API_VERSION`
- Value: `2024-02-15-preview`

## Visual Guide

```
Azure Portal → Search "glaze" → Click Web App
    ↓
Left Menu → Click "Configuration"
    ↓
Tab: "Application settings"
    ↓
Click "+ New application setting"
    ↓
Name: [paste variable name]
Value: [paste variable value]
    ↓
Click "OK"
    ↓
Repeat for each variable
    ↓
Click "Save" at top
    ↓
Click "Continue"
    ↓
Done! App restarts automatically
```

## After Adding Variables

1. **Wait 1-2 minutes** for the app to restart
2. **Check if it's working:**
   - Go to **Log stream** (left menu → Monitoring → Log stream)
   - You should see: `INFO: Uvicorn running on http://0.0.0.0:XXXX`
3. **Test the app:**
   - Open: `https://glaze.azurewebsites.net/health`
   - Should show: `{"status":"healthy"}`

## Tips

- **You can add multiple variables** before clicking Save
- **To edit later:** Click on any variable name
- **To delete:** Check the box next to variable and click Delete
- **All variables are in:** `.github/workflows/ENV_VARIABLES_LIST.txt`

## Troubleshooting

**Can't find the Web App?**
- Make sure you're signed into the correct Azure account
- Check if the app name is different (search for variations)

**Variables not saving?**
- Make sure you clicked **Save** at the top (not just OK on individual variables)
- Check for any error messages in red

**App still not working?**
- Check **Log stream** for error messages
- Make sure `PINECONE_API_KEY` and `ENVIRONMENT=production` are set
- Verify startup command is set: `bash startup.sh` (Configuration → General settings)


