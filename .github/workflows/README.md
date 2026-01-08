# GitHub Actions Workflows

This directory contains GitHub Actions workflows for CI/CD.

## Azure Deployment Workflow

The `azure-deploy.yml` workflow automatically deploys the backend to Azure Web App when:
- Code is pushed to the `main` branch
- The workflow is manually triggered via `workflow_dispatch`

### Setup Instructions

1. **Get Azure Publish Profile**:
   - Go to Azure Portal > Your Web App > Get publish profile
   - Download the `.PublishSettings` file

2. **Add GitHub Secret**:
   - Go to your GitHub repository > Settings > Secrets and variables > Actions
   - Click "New repository secret"
   - Name: `AZURE_WEBAPP_PUBLISH_PROFILE`
   - Value: Copy the entire contents of the `.PublishSettings` file

3. **Configure App Name** (if different from 'glaze'):
   - Edit `.github/workflows/azure-deploy.yml`
   - Change `app-name: 'glaze'` to your Azure Web App name

4. **Configure Startup Command** (IMPORTANT - Required after first deployment):
   - Go to Azure Portal > Your Web App > Configuration > General settings
   - Set **Startup Command** to: `bash startup.sh`
   - Or use Azure CLI: `az webapp config set --name glaze --startup-file "bash startup.sh" --resource-group <your-rg>`
   - See `.github/workflows/SETUP_STARTUP_COMMAND.md` for detailed instructions

5. **Push to main branch**:
   - The workflow will automatically trigger and deploy

### Workflow Steps

1. **Build Job**:
   - Checks out code
   - Sets up Python 3.12
   - Creates virtual environment and installs dependencies (for validation)
   - Uploads artifact (excluding venv and cache files)

2. **Deploy Job**:
   - Downloads the artifact
   - Deploys to Azure Web App using the publish profile

### Important Notes

- Azure Web App will automatically build using Oryx (if `SCM_DO_BUILD_DURING_DEPLOYMENT` is enabled)
- Make sure all environment variables are set in Azure Portal
- The `startup.sh` script is used to start the application
- Check Azure Portal > Deployment Center for deployment status

