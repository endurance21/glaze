# Azure Credentials Setup for GitHub Actions

If you're getting "No credentials found" error, follow these steps:

## Option 1: Using Publish Profile (Recommended - Simpler)

1. **Get Publish Profile from Azure Portal**:
   - Go to [Azure Portal](https://portal.azure.com)
   - Navigate to your Web App (glaze)
   - Click **Get publish profile** button (top toolbar)
   - Download the `.PublishSettings` file

2. **Add to GitHub Secrets**:
   - Go to your GitHub repository
   - Settings → Secrets and variables → Actions
   - Click **New repository secret**
   - Name: `AZURE_WEBAPP_PUBLISH_PROFILE`
   - Value: **Open the `.PublishSettings` file in a text editor and copy the ENTIRE XML content**
   - Click **Add secret**

3. **Important**: The value should be the full XML content, starting with `<?xml version="1.0" encoding="utf-8"?>` and ending with `</publishData>`

## Option 2: Using Azure Service Principal (If Publish Profile Doesn't Work)

If publish profile doesn't work, you can use Azure Service Principal:

1. **Create Service Principal**:
   ```bash
   az ad sp create-for-rbac --name "github-actions-glaze" \
     --role contributor \
     --scopes /subscriptions/{subscription-id}/resourceGroups/{resource-group} \
     --sdk-auth
   ```

2. **Copy the JSON output** - it will look like:
   ```json
   {
     "clientId": "...",
     "clientSecret": "...",
     "subscriptionId": "...",
     "tenantId": "..."
   }
   ```

3. **Add to GitHub Secrets**:
   - Name: `AZURE_CREDENTIALS`
   - Value: Paste the entire JSON output from step 2

4. **Update Workflow**:
   - Uncomment the "Azure Login" step in `.github/workflows/azure-deploy.yml`
   - Comment out the publish-profile deploy step

## Troubleshooting

### Error: "No credentials found"
- **Check secret name**: Must be exactly `AZURE_WEBAPP_PUBLISH_PROFILE` (case-sensitive)
- **Check secret value**: Must be the complete XML content from `.PublishSettings` file
- **Verify secret exists**: Go to Settings → Secrets and variables → Actions and confirm it's there

### Error: "Invalid publish profile"
- Make sure you copied the ENTIRE XML content, not just part of it
- The XML should start with `<?xml` and end with `</publishData>`
- Try downloading a fresh publish profile from Azure Portal

### Still not working?
- Try Option 2 (Service Principal) instead
- Check Azure Portal → Your Web App → Deployment Center for any error messages
- Verify your Azure Web App name is correct in the workflow (`app-name: 'glaze'`)


