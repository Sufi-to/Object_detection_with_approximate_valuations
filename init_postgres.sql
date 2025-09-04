-- PostgreSQL Database Initialization Script
-- This script creates the required tables for Orion Africa Credit Scoring

-- Enable UUID extension for generating UUIDs
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create users table
CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(255) PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create batches table
CREATE TABLE IF NOT EXISTS batches (
    batch_id VARCHAR(255) PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    loan_id VARCHAR(255) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'processing',
    total_files INTEGER NOT NULL,
    file_names TEXT,  -- JSON string of file names
    task_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    error_message TEXT,
    FOREIGN KEY (user_id) REFERENCES users (user_id)
);

-- Create analysis_results table
CREATE TABLE IF NOT EXISTS analysis_results (
    result_id SERIAL PRIMARY KEY,
    batch_id VARCHAR(255) NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    loan_id VARCHAR(255) NOT NULL,
    analysis_timestamp TIMESTAMP,
    images_with_exif INTEGER,
    images_without_exif INTEGER,
    total_assets_detected INTEGER,
    total_asset_value DECIMAL(15,2),
    asset_diversity_score INTEGER,
    location_stability_score DECIMAL(5,2),
    primary_device_model VARCHAR(255),
    device_tier_score INTEGER,
    exif_verification_rate VARCHAR(20),
    credit_features TEXT,  -- JSON string of all features
    processing_summary TEXT,  -- JSON string of processing summary
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (batch_id) REFERENCES batches (batch_id),
    FOREIGN KEY (user_id) REFERENCES users (user_id)
);

-- Create detected_assets table
CREATE TABLE IF NOT EXISTS detected_assets (
    asset_id SERIAL PRIMARY KEY,
    batch_id VARCHAR(255) NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    result_id INTEGER NOT NULL,
    asset_type VARCHAR(100) NOT NULL,
    asset_category VARCHAR(100) NOT NULL,
    estimated_value DECIMAL(15,2),
    condition_score DECIMAL(3,1),
    detection_confidence DECIMAL(5,4),
    device_model VARCHAR(255),
    timestamp VARCHAR(50),
    gps_latitude DECIMAL(10,7),
    gps_longitude DECIMAL(10,7),
    image_source VARCHAR(255),  -- Which image this asset was detected in
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (batch_id) REFERENCES batches (batch_id),
    FOREIGN KEY (user_id) REFERENCES users (user_id),
    FOREIGN KEY (result_id) REFERENCES analysis_results (result_id)
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_batches_user_id ON batches (user_id);
CREATE INDEX IF NOT EXISTS idx_batches_loan_id ON batches (loan_id);
CREATE INDEX IF NOT EXISTS idx_batches_status ON batches (status);
CREATE INDEX IF NOT EXISTS idx_batches_created_at ON batches (created_at);

CREATE INDEX IF NOT EXISTS idx_analysis_results_batch_id ON analysis_results (batch_id);
CREATE INDEX IF NOT EXISTS idx_analysis_results_user_id ON analysis_results (user_id);
CREATE INDEX IF NOT EXISTS idx_analysis_results_loan_id ON analysis_results (loan_id);

CREATE INDEX IF NOT EXISTS idx_assets_batch_id ON detected_assets (batch_id);
CREATE INDEX IF NOT EXISTS idx_assets_user_id ON detected_assets (user_id);
CREATE INDEX IF NOT EXISTS idx_assets_result_id ON detected_assets (result_id);

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO orion_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO orion_user;

-- Create admin user for database management (optional)
-- GRANT ALL PRIVILEGES ON DATABASE orion_credit_scoring TO orion_user;
