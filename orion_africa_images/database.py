"""
Database models and configuration for the image analysis microservice.
Stores user batches, analysis results, and detected assets.
"""
import psycopg2
import psycopg2.extras
import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from contextlib import contextmanager

# Database connection URL
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://orion_user:orion_secure_password_2025@localhost:5432/orion_credit_scoring")

class DatabaseManager:
    """Manages database operations for the credit scoring system."""
    
    def __init__(self, db_path: str = DATABASE_PATH):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize the database with required tables."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Batches table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS batches (
                    batch_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    loan_id TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'processing',
                    total_files INTEGER NOT NULL,
                    file_names TEXT,  -- JSON string of file names
                    task_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP,
                    error_message TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            """)
            
            # Analysis results table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS analysis_results (
                    result_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    loan_id TEXT NOT NULL,
                    analysis_timestamp TIMESTAMP,
                    images_with_exif INTEGER,
                    images_without_exif INTEGER,
                    total_assets_detected INTEGER,
                    total_asset_value REAL,
                    asset_diversity_score INTEGER,
                    location_stability_score REAL,
                    primary_device_model TEXT,
                    device_tier_score INTEGER,
                    exif_verification_rate TEXT,
                    credit_features TEXT,  -- JSON string of all features
                    processing_summary TEXT,  -- JSON string of processing summary
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (batch_id) REFERENCES batches (batch_id),
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            """)
            
            # Detected assets table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS detected_assets (
                    asset_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    batch_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    result_id INTEGER NOT NULL,
                    asset_type TEXT NOT NULL,
                    asset_category TEXT NOT NULL,
                    estimated_value REAL,
                    condition_score REAL,
                    detection_confidence REAL,
                    device_model TEXT,
                    timestamp TEXT,
                    gps_latitude REAL,
                    gps_longitude REAL,
                    image_source TEXT,  -- Which image this asset was detected in
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (batch_id) REFERENCES batches (batch_id),
                    FOREIGN KEY (user_id) REFERENCES users (user_id),
                    FOREIGN KEY (result_id) REFERENCES analysis_results (result_id)
                )
            """)
            
            # Indexes for performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_batches_user_id ON batches (user_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_batches_status ON batches (status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_analysis_user_id ON analysis_results (user_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_user_id ON detected_assets (user_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_assets_batch_id ON detected_assets (batch_id)")
            
            conn.commit()
    
    @contextmanager
    def get_connection(self):
        """Get database connection with context manager."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable dict-like access
        try:
            yield conn
        finally:
            conn.close()
    
    def create_user(self, user_id: str) -> bool:
        """Create a new user if not exists."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
                    (user_id,)
                )
                conn.commit()
                return cursor.rowcount > 0
            except Exception:
                return False
    
    def update_user_activity(self, user_id: str):
        """Update user's last activity timestamp."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET last_active = CURRENT_TIMESTAMP WHERE user_id = ?",
                (user_id,)
            )
            conn.commit()
    
    def create_batch(self, batch_id: str, user_id: str, total_files: int, 
                    file_names: List[str], task_id: str, loan_id: str = None) -> bool:
        """Create a new batch record."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("""
                    INSERT INTO batches (batch_id, user_id, loan_id, total_files, file_names, task_id)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (batch_id, user_id, loan_id, total_files, json.dumps(file_names), task_id))
                conn.commit()
                return True
            except Exception:
                return False
    
    def update_batch_status(self, batch_id: str, status: str, error_message: str = None) -> bool:
        """Update batch status."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                if status == 'completed':
                    cursor.execute("""
                        UPDATE batches 
                        SET status = ?, completed_at = CURRENT_TIMESTAMP, error_message = ?
                        WHERE batch_id = ?
                    """, (status, error_message, batch_id))
                else:
                    cursor.execute("""
                        UPDATE batches 
                        SET status = ?, error_message = ?
                        WHERE batch_id = ?
                    """, (status, error_message, batch_id))
                conn.commit()
                return cursor.rowcount > 0
            except Exception:
                return False
    
    def save_analysis_result(self, batch_id: str, user_id: str, final_report: Dict[str, Any], loan_id: str = None) -> Optional[int]:
        """Save the complete analysis result."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                # Extract key metrics from the report
                credit_features = final_report.get('credit_features', {})
                
                cursor.execute("""
                    INSERT INTO analysis_results (
                        batch_id, user_id, loan_id, analysis_timestamp, images_with_exif,
                        images_without_exif, total_assets_detected, total_asset_value,
                        asset_diversity_score, location_stability_score, primary_device_model,
                        device_tier_score, exif_verification_rate, credit_features, processing_summary
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    batch_id,
                    user_id,
                    loan_id,
                    final_report.get('analysis_timestamp'),
                    final_report.get('images_with_exif_data', 0),
                    final_report.get('images_without_exif_data', 0),
                    final_report.get('total_assets_detected', 0),
                    credit_features.get('total_asset_value', 0),
                    credit_features.get('asset_diversity_score', 0),
                    credit_features.get('location_stability_score', 0),
                    credit_features.get('primary_device_model'),
                    credit_features.get('primary_device_tier_score', 50),
                    final_report.get('summary', {}).get('exif_verification_rate', '0.0%'),
                    json.dumps(credit_features),
                    json.dumps(final_report.get('summary', {}))
                ))
                
                result_id = cursor.lastrowid
                
                # Save individual detected assets
                raw_assets = final_report.get('raw_asset_data', [])
                for asset in raw_assets:
                    gps_coords = asset.get('gps_coordinates', {})
                    cursor.execute("""
                        INSERT INTO detected_assets (
                            batch_id, user_id, result_id, asset_type, asset_category,
                            estimated_value, condition_score, detection_confidence,
                            device_model, timestamp, gps_latitude, gps_longitude, image_source
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        batch_id,
                        user_id,
                        result_id,
                        asset.get('asset_type'),
                        asset.get('asset_category'),
                        asset.get('estimated_value'),
                        asset.get('condition_score'),
                        asset.get('detection_confidence'),
                        asset.get('device_model'),
                        asset.get('timestamp'),
                        gps_coords.get('latitude') if isinstance(gps_coords, dict) else None,
                        gps_coords.get('longitude') if isinstance(gps_coords, dict) else None,
                        asset.get('image_source', 'unknown')
                    ))
                
                conn.commit()
                return result_id
            except Exception as e:
                print(f"Error saving analysis result: {e}")
                return None
    
    def get_user_batches(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get all batches for a user."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT batch_id, status, total_files, file_names, created_at, completed_at, error_message
                FROM batches 
                WHERE user_id = ? 
                ORDER BY created_at DESC 
                LIMIT ?
            """, (user_id, limit))
            
            batches = []
            for row in cursor.fetchall():
                batch = dict(row)
                if batch['file_names']:
                    batch['file_names'] = json.loads(batch['file_names'])
                batches.append(batch)
            
            return batches
    
    def get_batch_details(self, batch_id: str, user_id: str = None) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific batch."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get batch info
            if user_id:
                cursor.execute("""
                    SELECT * FROM batches WHERE batch_id = ? AND user_id = ?
                """, (batch_id, user_id))
            else:
                cursor.execute("SELECT * FROM batches WHERE batch_id = ?", (batch_id,))
            
            batch_row = cursor.fetchone()
            if not batch_row:
                return None
            
            batch = dict(batch_row)
            if batch['file_names']:
                batch['file_names'] = json.loads(batch['file_names'])
            
            # Get analysis result if completed
            if batch['status'] == 'completed':
                cursor.execute("""
                    SELECT * FROM analysis_results WHERE batch_id = ?
                """, (batch_id,))
                
                result_row = cursor.fetchone()
                if result_row:
                    result = dict(result_row)
                    if result['credit_features']:
                        result['credit_features'] = json.loads(result['credit_features'])
                    if result['processing_summary']:
                        result['processing_summary'] = json.loads(result['processing_summary'])
                    
                    # Get detected assets for this result
                    cursor.execute("""
                        SELECT * FROM detected_assets WHERE batch_id = ? AND result_id = ?
                        ORDER BY estimated_value DESC
                    """, (batch_id, result['result_id']))
                    
                    assets = [dict(row) for row in cursor.fetchall()]
                    result['detected_assets'] = assets
                    
                    batch['analysis_result'] = result
            
            return batch
    
    def get_user_statistics(self, user_id: str) -> Dict[str, Any]:
        """Get summary statistics for a user."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get batch counts
            cursor.execute("""
                SELECT status, COUNT(*) as count 
                FROM batches 
                WHERE user_id = ? 
                GROUP BY status
            """, (user_id,))
            
            batch_stats = {row['status']: row['count'] for row in cursor.fetchall()}
            
            # Get total assets and value
            cursor.execute("""
                SELECT COUNT(*) as total_assets, SUM(estimated_value) as total_value
                FROM detected_assets 
                WHERE user_id = ?
            """, (user_id,))
            
            asset_stats = dict(cursor.fetchone())
            
            # Get asset categories
            cursor.execute("""
                SELECT asset_category, COUNT(*) as count
                FROM detected_assets 
                WHERE user_id = ? 
                GROUP BY asset_category
                ORDER BY count DESC
            """, (user_id,))
            
            category_stats = {row['asset_category']: row['count'] for row in cursor.fetchall()}
            
            return {
                'batch_statistics': batch_stats,
                'asset_statistics': asset_stats,
                'asset_categories': category_stats,
                'total_batches': sum(batch_stats.values()),
                'total_assets': asset_stats.get('total_assets', 0),
                'total_estimated_value': asset_stats.get('total_value', 0) or 0
            }
    
    def get_analysis_result(self, batch_id: str) -> dict:
        """Get clean analysis result for a batch without processing logs."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT ar.*, b.user_id, b.status 
                    FROM analysis_results ar
                    JOIN batches b ON ar.batch_id = b.batch_id
                    WHERE ar.batch_id = ?
                """, (batch_id,))
                
                result_row = cursor.fetchone()
                if not result_row:
                    return None
                    
                result = dict(result_row)
                
                # Get detected assets from separate table
                cursor.execute("""
                    SELECT asset_type, asset_category, estimated_value, condition_score,
                           detection_confidence, device_model, timestamp, 
                           gps_latitude, gps_longitude, image_source
                    FROM detected_assets 
                    WHERE batch_id = ?
                """, (batch_id,))
                
                detected_assets = []
                for asset_row in cursor.fetchall():
                    asset = dict(asset_row)
                    # Format GPS coordinates if they exist
                    if asset['gps_latitude'] and asset['gps_longitude']:
                        asset['gps_coordinates'] = f"{asset['gps_latitude']},{asset['gps_longitude']}"
                    else:
                        asset['gps_coordinates'] = None
                    
                    # Remove individual lat/lng fields
                    del asset['gps_latitude']
                    del asset['gps_longitude']
                    
                    detected_assets.append(asset)
                
                # Parse JSON fields
                credit_features = {}
                if result['credit_features']:
                    credit_features = json.loads(result['credit_features'])
                
                processing_summary = {}
                if result['processing_summary']:
                    processing_summary = json.loads(result['processing_summary'])
                
                # Create clean result without processing logs
                clean_result = {
                    'batch_id': result['batch_id'],
                    'loan_id': result['loan_id'],
                    'analysis_timestamp': result['analysis_timestamp'],
                    'total_images_processed': (result.get('images_with_exif', 0) or 0) + (result.get('images_without_exif', 0) or 0),
                    'total_assets_detected': result['total_assets_detected'],
                    'credit_features': credit_features,
                    'detected_assets': detected_assets,
                    'summary': {
                        'total_estimated_value': result['total_asset_value'],
                        'exif_verification_rate': result['exif_verification_rate'],
                        'location_stability_score': result['location_stability_score'],
                        'primary_device_model': result['primary_device_model'],
                        'device_tier_score': result['device_tier_score']
                    }
                }
                
                return clean_result
        except Exception as e:
            print(f"Error in get_analysis_result: {e}")
            return None

# Global database instance
db = DatabaseManager()
