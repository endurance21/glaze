# Simple Setup Guide

## What This Does

1. **Sign Up/Sign In**: Email, name, password stored in `users` table
2. **Web URLs**: Store URLs user wants to search
3. **PDFs**: Store PDF name, path (on VM), and status (uploaded/processing/error)

## Quick Setup Steps

### 1. Create Supabase Project
- Go to https://supabase.com
- Create new project
- Get your credentials

### 2. Run SQL Schema

Go to **SQL Editor** in Supabase and run `database_schema.sql`

This creates 3 simple tables:
- `users` - email, name, password_hash
- `user_web_urls` - URLs user wants to search
- `user_pdfs` - PDF name, path, status

### 3. Add to `.env`

```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
```

### 4. That's It!

When users:
- **Sign up**: Email, name, password → stored in `users` table
- **Add web URL**: Stored in `user_web_urls` table
- **Upload PDF**: PDF name, path, status → stored in `user_pdfs` table
- **Login again**: All their data is there!

## API Endpoints

### Auth
- `POST /auth/signup` - {email, password, name}
- `POST /auth/signin` - {email, password}
- `POST /auth/verify` - {access_token} (user_id)

### User Data
- `GET /user/web-urls?user_id=xxx` - Get URLs
- `POST /user/web-urls?user_id=xxx` - Add URL {url: "..."}
- `DELETE /user/web-urls?user_id=xxx` - Remove URL {url: "..."}
- `GET /user/pdfs?user_id=xxx` - Get PDFs

### Upload
- `POST /upload?user_id=xxx` - Upload PDF (saves to user_pdfs table)

## How It Works

1. User signs up → Creates record in `users` table
2. User adds web URL → Creates record in `user_web_urls` table
3. User uploads PDF → Saves file, creates record in `user_pdfs` table with path and status
4. User logs in again → All data is retrieved from tables

Simple and straightforward!






