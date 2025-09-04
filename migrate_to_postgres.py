#!/usr/bin/env python3
"""
Migration script to transfer data from SQLite to PostgreSQL.
Run this script to migrate existing data when switching databases.
"""
import sqlite3
import psycopg2
import psycopg2.extras
import json
import os
from datetime import datetime

# Database connections
SQLITE_PATH = "/app/data/orion_credit_scoring.db"
POSTGRES_URL = os.getenv("DATABASE_URL", "postgresql://orion_user:orion_secure_password_2025@postgres:5432/orion_credit_scoring")

def migrate_data():
    """Migrate data from SQLite to PostgreSQL."""
    print("🔄 Starting data migration from SQLite to PostgreSQL...")
    
    # Check if SQLite database exists
    if not os.path.exists(SQLITE_PATH):
        print("ℹ️ No SQLite database found. Skipping migration.")
        return
    
    try:
        # Connect to SQLite
        sqlite_conn = sqlite3.connect(SQLITE_PATH)
        sqlite_conn.row_factory = sqlite3.Row
        sqlite_cursor = sqlite_conn.cursor()
        
        # Connect to PostgreSQL
        postgres_conn = psycopg2.connect(POSTGRES_URL)
        postgres_cursor = postgres_conn.cursor()
        
        print("✅ Database connections established")
        
        # Migrate users
        print("📥 Migrating users...")
        sqlite_cursor.execute("SELECT * FROM users")
        users = sqlite_cursor.fetchall()
        
        for user in users:
            postgres_cursor.execute("""
                INSERT INTO users (user_id, created_at, last_active)
                VALUES (%s, %s, %s)
                ON CONFLICT (user_id) DO NOTHING
            """, (user['user_id'], user['created_at'], user['last_active']))
        
        print(f"✅ Migrated {len(users)} users")
        
        # Migrate batches
        print("📥 Migrating batches...")
        sqlite_cursor.execute("SELECT * FROM batches")
        batches = sqlite_cursor.fetchall()
        
        for batch in batches:
            # Handle loan_id field (might not exist in old SQLite schema)
            loan_id = batch.get('loan_id', 'MIGRATED-BATCH')
            
            postgres_cursor.execute("""
                INSERT INTO batches (batch_id, user_id, loan_id, status, total_files, file_names, task_id, created_at, completed_at, error_message)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (batch_id) DO NOTHING
            """, (
                batch['batch_id'], batch['user_id'], loan_id, batch['status'],
                batch['total_files'], batch['file_names'], batch.get('task_id'),
                batch['created_at'], batch.get('completed_at'), batch.get('error_message')
            ))
        
        print(f"✅ Migrated {len(batches)} batches")
        
        # Migrate analysis_results
        print("📥 Migrating analysis results...")
        sqlite_cursor.execute("SELECT * FROM analysis_results")
        results = sqlite_cursor.fetchall()
        
        for result in results:
            # Handle loan_id field (might not exist in old SQLite schema)
            loan_id = result.get('loan_id', 'MIGRATED-RESULT')
            
            postgres_cursor.execute("""
                INSERT INTO analysis_results (
                    result_id, batch_id, user_id, loan_id, analysis_timestamp,
                    images_with_exif, images_without_exif, total_assets_detected,
                    total_asset_value, asset_diversity_score, location_stability_score,
                    primary_device_model, device_tier_score, exif_verification_rate,
                    credit_features, processing_summary, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (result_id) DO NOTHING
            """, (
                result['result_id'], result['batch_id'], result['user_id'], loan_id,
                result.get('analysis_timestamp'), result.get('images_with_exif'),
                result.get('images_without_exif'), result.get('total_assets_detected'),
                result.get('total_asset_value'), result.get('asset_diversity_score'),
                result.get('location_stability_score'), result.get('primary_device_model'),
                result.get('device_tier_score'), result.get('exif_verification_rate'),
                result.get('credit_features'), result.get('processing_summary'),
                result.get('created_at')
            ))
        
        print(f"✅ Migrated {len(results)} analysis results")
        
        # Migrate detected_assets
        print("📥 Migrating detected assets...")
        sqlite_cursor.execute("SELECT * FROM detected_assets")
        assets = sqlite_cursor.fetchall()
        
        for asset in assets:
            postgres_cursor.execute("""
                INSERT INTO detected_assets (
                    asset_id, batch_id, user_id, result_id, asset_type, asset_category,
                    estimated_value, condition_score, detection_confidence, device_model,
                    timestamp, gps_latitude, gps_longitude, image_source, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (asset_id) DO NOTHING
            """, (
                asset['asset_id'], asset['batch_id'], asset['user_id'],
                asset['result_id'], asset['asset_type'], asset['asset_category'],
                asset.get('estimated_value'), asset.get('condition_score'),
                asset.get('detection_confidence'), asset.get('device_model'),
                asset.get('timestamp'), asset.get('gps_latitude'),
                asset.get('gps_longitude'), asset.get('image_source'),
                asset.get('created_at')
            ))
        
        print(f"✅ Migrated {len(assets)} detected assets")
        
        # Commit all changes
        postgres_conn.commit()
        
        # Close connections
        sqlite_conn.close()
        postgres_conn.close()
        
        print("🎉 Migration completed successfully!")
        print(f"📊 Summary:")
        print(f"   - Users: {len(users)}")
        print(f"   - Batches: {len(batches)}")
        print(f"   - Analysis Results: {len(results)}")
        print(f"   - Detected Assets: {len(assets)}")
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        if 'postgres_conn' in locals():
            postgres_conn.rollback()
        raise

if __name__ == "__main__":
    migrate_data()
