# Google Sign-In Setup Guide

This guide will help you set up Google OAuth authentication for Glaze using Supabase.

## Step 1: Create Google OAuth Credentials

1. **Go to Google Cloud Console**
   - Visit: https://console.cloud.google.com/
   - Sign in with your Google account

2. **Create or Select a Project**
   - Click the project dropdown at the top
   - Click "New Project" or select an existing one
   - Give it a name (e.g., "Glaze App")

3. **Enable Google+ API**
   - Go to **APIs & Services** → **Library**
   - Search for "Google+ API" or "People API"
   - Click on it and click **Enable**

4. **Create OAuth 2.0 Credentials**
   - Go to **APIs & Services** → **Credentials**
   - Click **+ CREATE CREDENTIALS** → **OAuth client ID**
   - If prompted, configure the OAuth consent screen first:
     - Choose **External** (unless you have a Google Workspace)
     - Fill in:
       - App name: `Glaze`
       - User support email: Your email
       - Developer contact: Your email
     - Click **Save and Continue**
     - Add scopes: `email`, `profile`, `openid`
     - Click **Save and Continue**
     - Add test users (your email) if needed
     - Click **Save and Continue** → **Back to Dashboard**

5. **Create OAuth Client ID**
   - Application type: **Web application**
   - Name: `Glaze Web Client`
   - **Authorized JavaScript origins:**
     - For local development: `http://localhost:5000`
     - For production: `https://your-domain.com` (your Azure Container App URL)
   - **Authorized redirect URIs:**
     - For local: `http://localhost:5000/auth/callback`
     - For Supabase: `https://YOUR_PROJECT_ID.supabase.co/auth/v1/callback`
     - For production: `https://your-domain.com/auth/callback`
   - Click **Create**
   - **Copy the Client ID and Client Secret** (you'll need these!)

## Step 2: Configure Supabase

1. **Go to Supabase Dashboard**
   - Visit: https://supabase.com/dashboard
   - Select your project

2. **Enable Google Provider**
   - Go to **Authentication** → **Providers**
   - Find **Google** and click to enable it
   - Enter:
     - **Client ID (for OAuth)**: Paste your Google Client ID
     - **Client Secret (for OAuth)**: Paste your Google Client Secret
   - Click **Save**

3. **Configure Redirect URLs**
   - Go to **Authentication** → **URL Configuration**
   - **Site URL**: 
     - Local: `http://localhost:5000`
     - Production: `https://your-domain.com`
   - **Redirect URLs**: Add:
     - `http://localhost:5000/auth/callback` (local)
     - `https://your-domain.com/auth/callback` (production)
     - `https://YOUR_PROJECT_ID.supabase.co/auth/v1/callback` (Supabase callback)

## Step 3: Update Backend Environment Variables

**✅ GOOD NEWS**: Your app is already configured to serve frontend and backend from the same server! This is the **best setup for OAuth**.

### Architecture
- **Single Server**: Frontend (React) and Backend (FastAPI) run on the same port
- **Production**: Backend serves built frontend from `/dist` directory
- **Local Dev**: Frontend on port 5000, Backend on port 5001 (but OAuth redirects to 5000)

Add to your `backend/.env` file:

```env
# Google OAuth (via Supabase)
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-anon-key-here
AUTH_REDIRECT_URL=https://your-domain.com/auth/callback
```

For **local development**:
```env
# With Vite proxy (recommended - everything on port 5000):
AUTH_REDIRECT_URL=http://localhost:5000/auth/callback

# OR without proxy (redirect to backend directly):
# AUTH_REDIRECT_URL=http://localhost:5001/auth/callback
```

For **production (Azure Container Apps)**:
```env
AUTH_REDIRECT_URL=https://glaze-web-app.wonderfulwave-6aac7720.westus2.azurecontainerapps.io/auth/callback
```

### Why Single Server is Better for OAuth:
1. ✅ **Same Origin**: No CORS issues with OAuth redirects
2. ✅ **Simpler**: One redirect URL to configure
3. ✅ **Secure**: Cookies/sessions work seamlessly
4. ✅ **Already Set Up**: Your Dockerfile and backend already do this!

## Step 4: Update Azure Container Apps Environment Variables

If deploying to Azure, add these to your Container App:

```bash
# Use the setup-env-vars.sh script or Azure Portal
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-anon-key-here
AUTH_REDIRECT_URL=https://glaze-web-app.wonderfulwave-6aac7720.westus2.azurecontainerapps.io/auth/callback
```

## Step 5: Test the Setup

1. **Start your backend locally** (if testing locally)
2. **Click "Continue with Google"** in the frontend
3. **You should be redirected to Google** to sign in
4. **After signing in**, you'll be redirected back to your app

## Troubleshooting

### Error: "redirect_uri_mismatch"
- Make sure the redirect URI in Google Console matches exactly
- Check both local and production URLs are added
- Include the Supabase callback URL: `https://YOUR_PROJECT_ID.supabase.co/auth/v1/callback`

### Error: "Invalid client"
- Verify your Google Client ID and Secret in Supabase
- Make sure Google+ API is enabled in Google Cloud Console

### Error: "OAuth consent screen not configured"
- Complete the OAuth consent screen setup in Google Cloud Console
- Add your email as a test user if the app is in testing mode

### Users not being created
- Check Supabase logs in the dashboard
- Verify the database schema has the `users` table
- Check that Supabase Auth is properly configured

## What You Need to Provide

1. **Google Client ID** - From Google Cloud Console
2. **Google Client Secret** - From Google Cloud Console  
3. **Supabase Project URL** - Already have this
4. **Supabase Anon Key** - Already have this
5. **Your production domain** - For redirect URLs

That's it! Once you configure these, Google sign-in will work automatically.

