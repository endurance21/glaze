# Quick Fix for Permission Error

## The Problem
You're getting: `permission denied for schema public`

This happens because the **anon key** doesn't have permission to create tables.

## Solution: Run SQL in Supabase SQL Editor (Easiest!)

1. Go to your Supabase Dashboard
2. Click **SQL Editor** (left sidebar)
3. Click **New Query**
4. Copy and paste the entire contents of `database_schema.sql`
5. Click **Run** (or press Cmd/Ctrl + Enter)

That's it! The SQL Editor has admin access, so it can create tables.

## Alternative: Use Database Password (For Auto-Migrations)

If you want automatic migrations on startup:

1. Go to **Project Settings** → **Database**
2. Find **Connection string** section
3. Copy the **password** from the connection string
4. Add to `.env`:
   ```env
   SUPABASE_DB_PASSWORD=your-database-password-here
   ```

Then the app will run migrations automatically on startup.

## What the SQL Does

Creates 3 simple tables:
- `users` - email, name, password_hash
- `user_web_urls` - URLs user wants to search  
- `user_pdfs` - PDF name, path, status

No RLS policies needed for this simple setup!






