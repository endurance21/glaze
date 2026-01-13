# Render Deployment Checklist

Use this checklist to ensure a smooth deployment to Render.

## Pre-Deployment

- [ ] Code is pushed to Git repository (GitHub/GitLab/Bitbucket)
- [ ] All environment variables documented
- [ ] Tested locally with production-like settings
- [ ] Database migrations tested
- [ ] API endpoints tested

## Environment Variables Setup

### Backend Service - Required
- [ ] `PINECONE_API_KEY` - Your Pinecone API key
- [ ] `PINECONE_INDEX_NAME` - Your Pinecone index name (default: `rag-oss`)
- [ ] `SUPABASE_URL` - Your Supabase project URL
- [ ] `SUPABASE_KEY` - Your Supabase anon key
- [ ] `SUPABASE_SERVICE_ROLE_KEY` - Your Supabase service role key
- [ ] `AUTH_REDIRECT_URL` - Frontend callback URL (e.g., `https://your-frontend.onrender.com/auth/callback`)

### Backend Service - Optional
- [ ] `TAVILY_API_KEY` - For web search functionality
- [ ] `OLLAMA_BASE_URL` - If using remote Ollama instance
- [ ] `CORS_ORIGINS_STR` - Frontend URL(s) for CORS (JSON array or comma-separated)
- [ ] `PINECONE_NAMESPACE` - If using Pinecone namespaces
- [ ] `PINECONE_HOST` - For serverless Pinecone indexes

### Frontend Service - Required
- [ ] `VITE_API_BASE_URL` - Backend service URL (e.g., `https://your-backend.onrender.com`)

## Deployment Steps

### Using render.yaml (Recommended)
- [ ] Repository connected to Render
- [ ] Blueprint created from `render.yaml`
- [ ] Both services created automatically
- [ ] Environment variables set for backend service
- [ ] Environment variables set for frontend service

### Manual Deployment
- [ ] Backend web service created
- [ ] Backend build command: `pip install -r backend/requirements.txt`
- [ ] Backend start command: `cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- [ ] Frontend web service created
- [ ] Frontend build command: `npm install && npm run build`
- [ ] Frontend start command: `npm run preview`
- [ ] Environment variables configured

## Post-Deployment

- [ ] Backend service is running (check logs)
- [ ] Frontend service is running (check logs)
- [ ] Database migrations completed successfully
- [ ] Backend API accessible at provided URL
- [ ] Frontend accessible at provided URL
- [ ] Frontend can communicate with backend (check browser console)
- [ ] CORS configured correctly
- [ ] Auth redirect URL updated and working
- [ ] Test file upload functionality
- [ ] Test chat functionality
- [ ] Test authentication flow

## Testing Checklist

- [ ] User can sign up
- [ ] User can sign in
- [ ] User can upload PDFs
- [ ] User can add web URLs
- [ ] User can chat with documents
- [ ] User can view sources
- [ ] User can delete resources
- [ ] Error handling works correctly
- [ ] Loading states display properly

## Production Considerations

- [ ] Upgrade from free tier (if needed for always-on service)
- [ ] Set up custom domain (optional)
- [ ] Configure monitoring and alerts
- [ ] Set up file storage solution (Supabase Storage/S3) for PDFs
- [ ] Review security settings
- [ ] Enable HTTPS (automatic on Render)
- [ ] Set up backup strategy for database
- [ ] Document deployment process for team

## Troubleshooting

If deployment fails:
- [ ] Check build logs for errors
- [ ] Verify all environment variables are set
- [ ] Check Python/Node version compatibility
- [ ] Verify dependencies in requirements.txt/package.json
- [ ] Check service logs for runtime errors
- [ ] Verify database connectivity
- [ ] Check CORS configuration
- [ ] Verify API endpoints are accessible

## Quick Reference

### Service URLs Format
- Backend: `https://personal-ai-assistant-backend.onrender.com`
- Frontend: `https://personal-ai-assistant-frontend.onrender.com`

### Common Commands
```bash
# View logs (in Render Dashboard)
# Go to Service → Logs

# Restart service
# Go to Service → Manual Deploy → Clear build cache & deploy
```

### Important Notes
- Free tier services spin down after 15 minutes of inactivity
- First request after spin-down takes 30-60 seconds
- Files in `resources/` directory are ephemeral (use cloud storage)
- PORT is automatically set by Render (don't set manually)






