# OAuth Troubleshooting Guide

## Error: redirect_uri_mismatch

This error means the redirect URI in your OAuth request doesn't match what's configured in Google Cloud Console.

### For Supabase OAuth (Current Setup)

Since we're using Supabase for OAuth, the flow is:
1. User clicks "Sign in with Google"
2. App redirects to Supabase: `https://YOUR_PROJECT_ID.supabase.co/auth/v1/authorize?provider=google&redirect_to=YOUR_APP_URL`
3. Supabase redirects to Google
4. **Google redirects back to Supabase**: `https://YOUR_PROJECT_ID.supabase.co/auth/v1/callback` ← This is what Google sees!
5. Supabase processes the auth and redirects to your app

### Solution

**In Google Cloud Console**, you MUST add Supabase's callback URL:

1. Go to **APIs & Services** → **Credentials**
2. Click on your OAuth 2.0 Client ID
3. Under **Authorized redirect URIs**, add:
   ```
   https://YOUR_PROJECT_ID.supabase.co/auth/v1/callback
   ```
4. Replace `YOUR_PROJECT_ID` with your actual Supabase project ID
5. **Important**: 
   - Must be `https://` (not `http://`)
   - Must be exactly `/auth/v1/callback` (not `/auth/v1/callback/`)
   - No trailing slashes
   - Case-sensitive

### How to Find Your Supabase Project ID

1. Go to Supabase Dashboard
2. Select your project
3. Go to **Project Settings** → **API**
4. Look at **Project URL** - it will be like `https://abcdefgh.supabase.co`
5. The project ID is `abcdefgh` (the part before `.supabase.co`)
6. So the redirect URI is: `https://abcdefgh.supabase.co/auth/v1/callback`

### Verify Your Setup

1. Check your `backend/.env` file:
   ```env
   SUPABASE_URL=https://YOUR_PROJECT_ID.supabase.co
   AUTH_REDIRECT_URL=http://localhost:5000/auth/callback  # This is where Supabase redirects AFTER auth
   ```

2. Check Google Cloud Console:
   - **Authorized redirect URIs** should include: `https://YOUR_PROJECT_ID.supabase.co/auth/v1/callback`

3. Check Supabase Dashboard:
   - **Authentication** → **URL Configuration**
   - **Redirect URLs** should include: `http://localhost:5000/auth/callback` (for local)

### Common Mistakes

❌ **Wrong**: Adding `http://localhost:5000/auth/callback` to Google (this is not where Google redirects)
✅ **Correct**: Adding `https://YOUR_PROJECT_ID.supabase.co/auth/v1/callback` to Google

❌ **Wrong**: Using `http://` instead of `https://` for Supabase URL
✅ **Correct**: Always use `https://` for Supabase URLs

❌ **Wrong**: Adding trailing slash: `https://...supabase.co/auth/v1/callback/`
✅ **Correct**: No trailing slash: `https://...supabase.co/auth/v1/callback`

### Testing

1. Make sure backend is running: `cd backend && uv run python main.py`
2. Make sure frontend is running: `npm run dev`
3. Open browser console (F12)
4. Click "Continue with Google"
5. Check the network tab to see the OAuth URL being generated
6. The URL should contain your Supabase URL

### Still Not Working?

1. **Clear browser cache** - OAuth errors can be cached
2. **Check Supabase logs** - Go to Supabase Dashboard → Logs → Auth Logs
3. **Verify Google Client ID/Secret** in Supabase Dashboard → Authentication → Providers → Google
4. **Wait a few minutes** - Google OAuth changes can take a few minutes to propagate

