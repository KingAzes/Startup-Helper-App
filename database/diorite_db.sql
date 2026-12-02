-- ============================================================================
-- DIORITE POSTGRESQL SCHEMA & REFERENCE SEED (diorite_db)
-- Note: Run `python seed.py` to populate live bcrypt-hashed accounts & records,
-- then run `pg_dump -U postgres -h localhost -p 5432 -F p -d diorite_db -f database/diorite_db_export.sql`
-- ============================================================================

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(160) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user',
    company_name VARCHAR(140) DEFAULT '',
    bio TEXT DEFAULT '',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS predictions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    startup_name VARCHAR(140) NOT NULL DEFAULT 'Untitled Venture',
    rd_spend DOUBLE PRECISION NOT NULL,
    administration DOUBLE PRECISION NOT NULL,
    marketing_spend DOUBLE PRECISION NOT NULL,
    state VARCHAR(40) NOT NULL,
    predicted_profit DOUBLE PRECISION NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS password_reset_requests (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    email VARCHAR(160) NOT NULL,
    reason TEXT NOT NULL DEFAULT 'Forgot account password',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    generated_temp_password VARCHAR(80),
    reviewed_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    admin_note TEXT DEFAULT '',
    email_sent BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    reviewed_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS email_logs (
    id SERIAL PRIMARY KEY,
    recipient_email VARCHAR(160) NOT NULL,
    subject VARCHAR(220) NOT NULL,
    body TEXT NOT NULL,
    delivery_mode VARCHAR(30) NOT NULL DEFAULT 'local_outbox',
    status VARCHAR(30) NOT NULL DEFAULT 'sent',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
