-- Minimal schema for Supabase / Postgres
-- Users table
CREATE TABLE IF NOT EXISTS userss (
    user_id TEXT PRIMARY KEY,
    email TEXT UNIQUE,
    name TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Trips table
CREATE TABLE IF NOT EXISTS trips (
    trip_id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES userss(user_id) ON DELETE CASCADE,
    source TEXT,
    destination TEXT,
    start_date DATE,
    end_date DATE,
    trip_type TEXT,
    budget_level TEXT,
    group_type TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
