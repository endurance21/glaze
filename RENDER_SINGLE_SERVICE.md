# Render Single Service Deployment Guide

This guide covers deploying both frontend and backend on a single Render web service.

## Architecture

- **Single Web Service**: FastAPI serves both the backend API and the frontend static files
- **Production Mode**: Frontend is built and served from the `dist/` directory
- **Development Mode**: Frontend runs separately (as before)

## How It Works

1. **Build Process**:
   - Frontend is built first (`npm run build` → creates `dist/` directory)
   - Backend dependencies are installed
   - Both are deployed together

2. **Runtime**:
   - FastAPI serves API endpoints (`/upload`, `/chat`, `/auth/*`, etc.)
   - FastAPI serves static files from `dist/` for all other routes
   - React Router handles client-side routing

3. **Environment Detection**:
   - Set `ENVIRONMENT=production` to enable static file serving
   - In development, frontend runs separately on port 5000

## Deployment Steps

### 1. Update render.yaml

The `render.yaml` file is already configured for single service deployment.

### 2. Set Environment Variables

In Render Dashboard → Your Service → Environment:

#### Required
```bash
ENVIRONMENT=production
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=rag-oss
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key
AUTH_REDIRECT_URL=https://your-service.onrender.com/auth/callback
```

#### Optional
```bash
TAVILY_API_KEY=your_tavily_api_key
# OLLAMA_BASE_URL defaults to http://localhost:11434 (Ollama runs locally)
# Set this only if using a remote Ollama instance:
# OLLAMA_BASE_URL=https://your-ollama-instance.com
CORS_ORIGINS_STR=["https://your-service.onrender.com"]
```

**Note**: Ollama is automatically installed and started on Render. The required models (`nomic-embed-text` and `llama3.1`) are downloaded automatically on first use. See [OLLAMA_SETUP.md](./OLLAMA_SETUP.md) for details.

**Note**: `VITE_API_BASE_URL` is NOT needed - the frontend uses relative URLs in production.

### 3. Deploy

1. Push your code to Git
2. Connect repository to Render
3. Create a new Web Service
4. Render will auto-detect `render.yaml` or configure manually:
   - **Build Command**: `npm install && npm run build && pip install -r backend/requirements.txt`
   - **Start Command**: `cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Environment**: Set `ENVIRONMENT=production`

## API Routes

All API routes work as before:
- `/upload` - PDF upload
- `/chat` - Chat endpoint
- `/auth/*` - Authentication
- `/user/*` - User resources
- `/health` - Health check
- `/sources/*` - Sources

## Frontend Routes

All other routes serve the React app:
- `/` - Landing page
- `/app` - Main app
- Any other route - Handled by React Router

## Local Development

In development mode (default):
- Frontend runs on `http://localhost:5000` (Vite dev server)
- Backend runs on `http://localhost:5001` (FastAPI)
- Set `VITE_API_BASE_URL=http://localhost:5001` in `.env` if needed

## Production

In production (`ENVIRONMENT=production`):
- Single service on one port
- Frontend built and served by FastAPI
- API and frontend on same origin (no CORS issues)
- Relative API URLs work automatically

## Troubleshooting

### Frontend not loading
- Check that `ENVIRONMENT=production` is set
- Verify `dist/` directory exists after build
- Check build logs for errors
- Ensure `dist/index.html` exists

### API routes returning 404
- API routes are defined before the catch-all route
- Check that route paths match exactly
- Verify routes don't conflict with static file paths

### Static assets not loading
- Check that `dist/assets/` directory exists
- Verify file paths in browser console
- Ensure assets are being built correctly

### Build fails
- Check Node.js version (should be 20.x)
- Check Python version (should be 3.12)
- Verify all dependencies in `package.json` and `requirements.txt`
- Check build logs for specific errors
- Ollama installation may fail silently - check if it's installed in startup logs

### Ollama/LLM not working
- Check that Ollama started successfully in logs
- Verify models are downloaded (check startup logs)
- First request may be slow (models download on first use)
- See [OLLAMA_SETUP.md](./OLLAMA_SETUP.md) for detailed troubleshooting

## Advantages of Single Service

✅ **Simpler deployment** - One service instead of two
✅ **Lower cost** - One service on free/starter plan
✅ **No CORS issues** - Same origin for API and frontend
✅ **Easier configuration** - Fewer environment variables
✅ **Better performance** - No network hop between services

## Migration from Two Services

If you previously deployed two services:

1. Delete the frontend service in Render
2. Update backend service:
   - Add `ENVIRONMENT=production`
   - Update build command to include frontend build
   - Remove `VITE_API_BASE_URL` (not needed)
3. Redeploy

## File Structure

```
project-root/
├── dist/                    # Frontend build output (created during build)
│   ├── index.html
│   ├── assets/
│   └── ...
├── backend/
│   └── app/
│       └── main.py          # FastAPI app (serves static files in prod)
├── src/                     # Frontend source
└── render.yaml              # Render configuration
```

## Notes

- The `dist/` directory is created during build and should be in `.gitignore`
- Static files are served efficiently by FastAPI
- React Router handles all client-side routing
- API routes take precedence over static file serving

