-- Database Schema for ConsultBae Assignment

CREATE TABLE IF NOT EXISTS candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE,
    phone TEXT UNIQUE,
    city TEXT,
    experience_years REAL,
    current_ctc REAL,
    applied_date DATE,
    skills TEXT,
    rate_hourly REAL,
    gig_status TEXT,
    cbnexus_verified BOOLEAN,
    cbnexus_projects_completed INTEGER DEFAULT 0,
    skill_category TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audio_submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    candidate_name TEXT NOT NULL,
    phone_number TEXT NOT NULL,
    audio_path TEXT NOT NULL,
    duration_seconds REAL NOT NULL,
    sample_rate_khz REAL NOT NULL,
    bitrate_kbps REAL NOT NULL,
    loudness_db REAL NOT NULL,
    noise_quality_estimate TEXT,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);