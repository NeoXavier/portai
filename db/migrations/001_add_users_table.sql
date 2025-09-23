-- Migration: Add users table
-- Date: 2025-01-19
-- Description: Add users table for user management

-- Users table for basic user information
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL UNIQUE,
    email TEXT,
    name TEXT,
    equity DECIMAL(12,2) DEFAULT 100000.00,
    risk_tolerance TEXT DEFAULT 'MODERATE' CHECK (risk_tolerance IN ('LOW', 'MODERATE', 'HIGH')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_users_user_id ON users (user_id);
CREATE INDEX IF NOT EXISTS idx_users_email ON users (email);
CREATE INDEX IF NOT EXISTS idx_users_created ON users (created_at);

-- Insert default user for testing
INSERT OR IGNORE INTO users (user_id, email, name, equity, risk_tolerance) VALUES
    ('demo_user', 'demo@portai.com', 'Demo User', 100000.00, 'MODERATE');
