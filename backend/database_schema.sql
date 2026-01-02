-- Simple Database Schema for Personal AI Assistant
-- Run this in Supabase SQL Editor (has admin access)

-- Users table (simple - email, name, password)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- User web URLs
CREATE TABLE IF NOT EXISTS user_web_urls (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(user_id, url)
);

-- User PDFs (store name, path, status)
CREATE TABLE IF NOT EXISTS user_pdfs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pdf_name TEXT NOT NULL,
    pdf_path TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'uploaded', -- 'uploaded' or 'processing' or 'error'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_user_web_urls_user_id ON user_web_urls(user_id);
CREATE INDEX IF NOT EXISTS idx_user_pdfs_user_id ON user_pdfs(user_id);
CREATE INDEX IF NOT EXISTS idx_user_pdfs_status ON user_pdfs(status);

-- IMPORTANT: Disable RLS (Row Level Security) for simple access
-- This allows the anon key to read/write to these tables
ALTER TABLE users DISABLE ROW LEVEL SECURITY;
ALTER TABLE user_web_urls DISABLE ROW LEVEL SECURITY;
ALTER TABLE user_pdfs DISABLE ROW LEVEL SECURITY;

-- Grant permissions to anon role (allows API access)
GRANT ALL ON users TO anon;
GRANT ALL ON user_web_urls TO anon;
GRANT ALL ON user_pdfs TO anon;

-- Also grant to authenticated role (if using Supabase Auth later)
GRANT ALL ON users TO authenticated;
GRANT ALL ON user_web_urls TO authenticated;
GRANT ALL ON user_pdfs TO authenticated;

GRANT USAGE ON SCHEMA public TO anon;
GRANT USAGE ON SCHEMA public TO authenticated;
GRANT USAGE ON SCHEMA public TO service_role;

