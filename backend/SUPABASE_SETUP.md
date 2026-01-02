# Supabase PostgreSQL Setup Guide

## 1. Create Supabase Project

1. Go to https://supabase.com
2. Sign in or create an account
3. Create a new project
4. Wait for the project to be ready (takes ~2 minutes)

## 2. Get Your Credentials

1. Go to **Project Settings** → **API**
2. Copy:
   - **Project URL** → This is your `SUPABASE_URL`
   - **anon public** key → This is your `SUPABASE_KEY`

## 3. Run Database Schema

1. Go to **SQL Editor** in Supabase dashboard
2. Click **New Query**
3. Copy and paste the contents of `database_schema.sql`
4. Click **Run** (or press Cmd/Ctrl + Enter)

This will create:
- `users` table (extends auth.users)
- `user_web_urls` table (whitelisted URLs)
- `chat_history` table (chat messages)
- Row Level Security (RLS) policies

## 4. Configure Email Settings (Optional but Recommended)

1. Go to **Authentication** → **Email Templates** in Supabase
2. Customize email templates if needed
3. Go to **Authentication** → **Settings**
4. Configure:
   - **Enable email confirmations** (recommended for production)
   - **Site URL**: `http://localhost:5000` (for development)
   - **Redirect URLs**: Add `http://localhost:5000/auth/callback`

## 5. Configure Environment Variables

Add to `backend/.env`:

```env
# Supabase PostgreSQL
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-anon-key-here
AUTH_REDIRECT_URL=http://localhost:5000/auth/callback

# Optional: For automatic migrations on startup
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key-here
SUPABASE_DB_PASSWORD=your-database-password-here
```

**Note on automatic migrations:**
- If you add `SUPABASE_DB_PASSWORD`, the app will automatically run migrations on startup
- Get the password from: **Project Settings** → **Database** → **Connection string** → Copy the password
- Get service_role key from: **Project Settings** → **API** → **service_role** key (keep this secret!)

## 6. Verify Setup

1. Start the backend: `./start.sh` or `cd backend && uv run python main.py`
2. Check logs for: `✅ Supabase client initialized`
3. Try signing up a user through the frontend

## 7. Database Tables

- **auth.users** (managed by Supabase) - User authentication
- **users** (custom) - User profile data (name, email, password_hash)
- **user_web_urls** - User's whitelisted web URLs
- **chat_history** - Chat messages (for history only, not training)

## 8. Email Verification

Supabase Auth handles email verification automatically:
- When a user signs up, Supabase sends a confirmation email
- Users must verify their email before signing in (if enabled)
- You can resend confirmation emails via `/auth/resend-confirmation` endpoint
- Email templates can be customized in Supabase dashboard

## 9. Security

- Row Level Security (RLS) is enabled
- Users can only access their own data
- Passwords are hashed and managed by Supabase Auth (bcrypt)
- Email verification handled by Supabase Auth
- Session tokens managed by Supabase Auth
- All authentication operations go through Supabase Auth

## 10. Troubleshooting

### Error: "Could not find the table 'public.users'"
- Make sure you ran the SQL schema in Supabase SQL Editor
- Check that the table exists in the **Table Editor**

### Error: "Invalid API key"
- Verify your `SUPABASE_KEY` is the **anon public** key (not service_role)
- Make sure there are no extra spaces in the `.env` file

### Error: "Connection refused"
- Check your `SUPABASE_URL` is correct
- Make sure your Supabase project is active (not paused)
