# Render Deployment Guide

This guide will help you deploy the Personal AI Assistant application to Render.

## Architecture Overview

You have two deployment options:

### Option A: Single Service (Recommended)
- **One Web Service** - FastAPI serves both backend API and frontend static files
- **Simpler** - One service, lower cost, no CORS issues
- See [RENDER_SINGLE_SERVICE.md](./RENDER_SINGLE_SERVICE.md) for details

### Option B: Two Services
- **Backend API** - FastAPI application (Python 3.12)
- **Frontend** - React + Vite application (Node.js)
- **More complex** - Two services, requires CORS configuration

## Prerequisites

1. A Render account (sign up at https://render.com)
2. Environment variables ready:
   - Pinecone API key and index name
   - Supabase URL, key, and service role key
   - Tavily API key (optional, for web search)
   - Ollama base URL (if using remote Ollama instance)
   - CORS origins for production

## Deployment Steps

### Recommended: Single Service Deployment

**See [RENDER_SINGLE_SERVICE.md](./RENDER_SINGLE_SERVICE.md) for the recommended single-service setup.**

The `render.yaml` file is configured for single-service deployment by default.

### Alternative: Two Services Deployment

### Option 1: Using render.yaml (Two Services)

1. **Push your code to GitHub/GitLab/Bitbucket**
   ```bash
   git add .
   git commit -m "Add Render deployment configuration"
   git push origin main
   ```

2. **Connect Repository to Render**
   - Go to https://dashboard.render.com
   - Click "New +" → "Blueprint"
   - Connect your repository
   - Render will automatically detect `render.yaml` and create both services

3. **Set Environment Variables**
   - Go to each service's Environment tab
   - Add the following variables (see Environment Variables section below)

### Option 2: Manual Service Creation

#### Backend Service

1. **Create Web Service**
   - Go to Render Dashboard → "New +" → "Web Service"
   - Connect your repository
   - Configure:
     - **Name**: `personal-ai-assistant-backend`
     - **Runtime**: `Python 3`
     - **Build Command**: `pip install -r backend/requirements.txt`
     - **Start Command**: `cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`

2. **Set Environment Variables** (see below)

#### Frontend Service

1. **Create Web Service**
   - Go to Render Dashboard → "New +" → "Web Service"
   - Connect your repository
   - Configure:
     - **Name**: `personal-ai-assistant-frontend`
     - **Runtime**: `Node`
     - **Build Command**: `npm install && npm run build`
     - **Start Command**: `npm run preview`
     - **Root Directory**: Leave empty (root of repo)

2. **Set Environment Variables**
   - `VITE_API_BASE_URL`: Your backend service URL (e.g., `https://personal-ai-assistant-backend.onrender.com`)

## Environment Variables

### Backend Service

Add these in the Render dashboard under your backend service's Environment tab:

#### Required
```bash
# Pinecone
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=rag-oss  # or your index name

# Supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key

# Auth
AUTH_REDIRECT_URL=https://your-frontend-url.onrender.com/auth/callback
```

#### Optional
```bash
# Web Search (Tavily)
TAVILY_API_KEY=your_tavily_api_key

# Ollama (if using remote instance)
OLLAMA_BASE_URL=https://your-ollama-instance.com

# CORS Origins (comma-separated or JSON array)
CORS_ORIGINS_STR=["https://your-frontend-url.onrender.com"]

# Pinecone (advanced)
PINECONE_NAMESPACE=your_namespace
PINECONE_HOST=your_pinecone_host  # For serverless indexes
```

### Frontend Service

```bash
# Backend API URL
VITE_API_BASE_URL=https://your-backend-service.onrender.com
```

**Note**: Render automatically sets the `PORT` environment variable for both services.

## Post-Deployment Configuration

### 1. Update CORS Settings

After deployment, update your backend's `CORS_ORIGINS_STR` environment variable to include your frontend URL:

```bash
CORS_ORIGINS_STR=["https://your-frontend-url.onrender.com"]
```

Or use comma-separated format:
```bash
CORS_ORIGINS_STR=https://your-frontend-url.onrender.com
```

### 2. Update Auth Redirect URL

Update `AUTH_REDIRECT_URL` in backend to match your frontend URL:
```bash
AUTH_REDIRECT_URL=https://your-frontend-url.onrender.com/auth/callback
```

### 3. Update Frontend API URL

Ensure `VITE_API_BASE_URL` in frontend service points to your backend service URL.

## Service URLs

After deployment, Render will provide URLs like:
- Backend: `https://personal-ai-assistant-backend.onrender.com`
- Frontend: `https://personal-ai-assistant-frontend.onrender.com`

## Database Migrations

Database migrations run automatically on backend startup via the `startup_event` in `app/main.py`. Ensure your Supabase credentials are correctly configured.

## File Storage

**Important**: Render's filesystem is ephemeral. Uploaded PDFs stored in the `resources/` directory will be lost on service restart.

**Recommended Solutions**:
1. Use Supabase Storage for PDF files
2. Use AWS S3 or similar cloud storage
3. Store files in Pinecone metadata (for small files)

## Monitoring & Logs

- View logs in Render Dashboard → Your Service → Logs
- Set up alerts in Render Dashboard → Your Service → Alerts
- Monitor service health and uptime

## Scaling

### Free Tier Limitations
- Services spin down after 15 minutes of inactivity
- First request after spin-down takes ~30-60 seconds

### Upgrade Options
- **Starter Plan**: $7/month per service - Always on, faster spin-up
- **Standard/Pro Plans**: Better performance, more resources

## Troubleshooting

### Backend Issues

1. **Import Errors**
   - Ensure all dependencies are in `backend/requirements.txt`
   - Check Python version matches (3.12)

2. **Database Connection Errors**
   - Verify Supabase credentials
   - Check network connectivity from Render

3. **Port Issues**
   - Ensure using `$PORT` in start command
   - Backend config should read from `PORT` env var

### Frontend Issues

1. **API Connection Errors**
   - Verify `VITE_API_BASE_URL` is set correctly
   - Check CORS settings in backend
   - Ensure backend service is running

2. **Build Errors**
   - Check Node version (should be 20.x)
   - Verify all dependencies in `package.json`

### Common Issues

1. **Services Not Starting**
   - Check logs in Render Dashboard
   - Verify environment variables are set
   - Ensure build commands complete successfully

2. **CORS Errors**
   - Update `CORS_ORIGINS_STR` with frontend URL
   - Restart backend service after updating

3. **Slow Response Times**
   - Free tier services spin down after inactivity
   - Consider upgrading to Starter plan for always-on service

## Custom Domain

To add a custom domain:

1. Go to your service in Render Dashboard
2. Click "Settings" → "Custom Domains"
3. Add your domain
4. Update DNS records as instructed
5. Update `AUTH_REDIRECT_URL` and `CORS_ORIGINS_STR` with new domain

## Security Considerations

1. **Never commit `.env` files** - Use Render's environment variables
2. **Use service role keys carefully** - Only in backend, never expose to frontend
3. **Enable HTTPS** - Render provides SSL certificates automatically
4. **Review CORS settings** - Only allow your frontend domain(s)

## Cost Estimation

- **Free Tier**: $0/month (with limitations)
- **Starter Plan**: ~$14/month (both services)
- **Standard Plan**: ~$25/month per service

## Support

- Render Documentation: https://render.com/docs
- Render Community: https://community.render.com
- Check service logs for debugging

## Next Steps

1. Deploy both services
2. Test API endpoints
3. Verify frontend-backend communication
4. Set up monitoring and alerts
5. Configure custom domain (optional)
6. Set up CI/CD for automatic deployments

