-- PostgreSQL Database Initialization Script

-- Create database (if not exists)
-- Note: This is usually done by POSTGRES_DB env var in Docker

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create validation_runs table
CREATE TABLE IF NOT EXISTS validation_runs (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    upload_time TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    rows_checked INTEGER NOT NULL,
    rows_failed INTEGER NOT NULL,
    status VARCHAR(50) NOT NULL,
    dataset VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for faster queries
CREATE INDEX IF NOT EXISTS idx_validation_runs_filename ON validation_runs(filename);
CREATE INDEX IF NOT EXISTS idx_validation_runs_upload_time ON validation_runs(upload_time DESC);
CREATE INDEX IF NOT EXISTS idx_validation_runs_status ON validation_runs(status);
CREATE INDEX IF NOT EXISTS idx_validation_runs_dataset ON validation_runs(dataset);

-- Create failures table (optional)
CREATE TABLE IF NOT EXISTS validation_failures (
    id SERIAL PRIMARY KEY,
    validation_run_id INTEGER NOT NULL REFERENCES validation_runs(id) ON DELETE CASCADE,
    csv_row INTEGER NOT NULL,
    rule VARCHAR(255) NOT NULL,
    severity VARCHAR(50) NOT NULL DEFAULT 'warning',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_validation_failures_run_id ON validation_failures(validation_run_id);
CREATE INDEX IF NOT EXISTS idx_validation_failures_rule ON validation_failures(rule);

-- Create statistics view
CREATE OR REPLACE VIEW validation_statistics AS
SELECT 
    DATE(upload_time) as date,
    COUNT(*) as total_runs,
    SUM(CASE WHEN status = 'PASS' THEN 1 ELSE 0 END) as passed_runs,
    SUM(CASE WHEN status = 'WARN' THEN 1 ELSE 0 END) as warned_runs,
    SUM(CASE WHEN status = 'FAIL' THEN 1 ELSE 0 END) as failed_runs,
    SUM(rows_checked) as total_rows_checked,
    SUM(rows_failed) as total_rows_failed,
    ROUND(SUM(CASE WHEN status = 'PASS' THEN 1 ELSE 0 END)::numeric / COUNT(*) * 100, 2) as pass_rate
FROM validation_runs
GROUP BY DATE(upload_time)
ORDER BY date DESC;

-- Create performance monitoring table
CREATE TABLE IF NOT EXISTS performance_metrics (
    id SERIAL PRIMARY KEY,
    operation VARCHAR(255) NOT NULL,
    duration_ms FLOAT NOT NULL,
    rows_processed INTEGER,
    status VARCHAR(50) NOT NULL DEFAULT 'success',
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_performance_metrics_operation ON performance_metrics(operation);
CREATE INDEX IF NOT EXISTS idx_performance_metrics_recorded_at ON performance_metrics(recorded_at DESC);

-- Enable row-level security (optional)
ALTER TABLE validation_runs ENABLE ROW LEVEL SECURITY;

-- Grant permissions (adjust as needed)
-- GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO app_user;
