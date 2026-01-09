# Using uv for Dependency Management in Azure

The deployment now uses `uv` for dependency management, just like your local setup!

## How It Works

1. **Deployment includes:**
   - `backend/pyproject.toml` - Your dependency definitions
   - `backend/uv.lock` - Locked dependency versions (if present)
   - `backend/startup.sh` - Updated to use uv

2. **Startup process:**
   - Installs `uv` if not present
   - Runs `uv sync` to install dependencies from `pyproject.toml`
   - Uses uv's virtual environment (`.venv` or `venv`)
   - Starts the app with uvicorn

## Benefits

✅ **Same as local**: Uses `pyproject.toml` and `uv.lock`  
✅ **Faster**: uv is much faster than pip  
✅ **Consistent**: Same dependency resolution as local  
✅ **No requirements.txt needed**: Uses `pyproject.toml` directly

## Disable Oryx Build (Optional)

Since we're using uv, you can disable Oryx build to speed up deployment:

1. Go to Azure Portal → Your Web App → Configuration → Application settings
2. Find `SCM_DO_BUILD_DURING_DEPLOYMENT`
3. Set it to `false` or delete it
4. Click **Save**

This will skip Oryx's pip install step since uv handles everything.

## Updating Dependencies

Just like locally:

1. **Add dependency locally:**
   ```bash
   cd backend
   uv add package-name
   ```

2. **Commit and push:**
   ```bash
   git add backend/pyproject.toml backend/uv.lock
   git commit -m "Add package-name"
   git push origin main
   ```

3. **Azure will automatically:**
   - Deploy the updated `pyproject.toml` and `uv.lock`
   - Run `uv sync` on startup
   - Install the new dependency

## Troubleshooting

**If uv installation fails:**
- Check Azure logs for errors
- The script falls back to system python if uv fails

**If dependencies don't install:**
- Check that `pyproject.toml` is in the deployed files
- Verify `uv.lock` exists (optional but recommended)
- Check startup logs for uv sync errors


