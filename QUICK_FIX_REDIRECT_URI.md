# Quick Fix: redirect_uri_mismatch Error

## The Problem
Google is trying to redirect to: `https://npzdiqmgjjhgfspqobgt.supabase.co/auth/v1/callback`
But this URL is NOT registered in your Google Cloud Console.

## The Fix (2 minutes)

### Step 1: Go to Google Cloud Console
1. Visit: https://console.cloud.google.com/apis/credentials
2. Find your OAuth 2.0 Client ID (the one you created for Glaze)
3. Click on it to edit

### Step 2: Add the Redirect URI
1. Scroll down to **Authorized redirect URIs**
2. Click **+ ADD URI**
3. Add **EXACTLY** this (copy-paste, no changes):
   ```
   https://npzdiqmgjjhgfspqobgt.supabase.co/auth/v1/callback
   ```
4. Click **SAVE**

### Step 3: Wait
- Wait 1-2 minutes for changes to propagate
- Try signing in again

## Important Notes

✅ **DO add this**: `https://npzdiqmgjjhgfspqobgt.supabase.co/auth/v1/callback`

❌ **DON'T add these** (Google never redirects to them):
- `http://localhost:5000/auth/callback` (not needed for Google)
- `https://your-domain.com/auth/callback` (not needed for Google)

## Why?
When using Supabase OAuth:
- Google redirects to: `https://npzdiqmgjjhgfspqobgt.supabase.co/auth/v1/callback` ← **This is what Google sees**
- Supabase then redirects to: `http://localhost:5000/auth/callback` ← Your app (handled by Supabase)

So Google only needs the Supabase URL, not your app URL.

## Verify It's Added
After adding, you should see in Google Cloud Console:
```
Authorized redirect URIs:
  https://npzdiqmgjjhgfspqobgt.supabase.co/auth/v1/callback
```

That's it! After saving and waiting a minute, try again.

