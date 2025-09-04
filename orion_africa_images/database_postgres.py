"""
PostgreSQL Database operations for the Orion Africa Credit Scoring system.
Handles all PostgreSQL database connections and CRUD operations.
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
    """Manages PostgreSQL database operations for the credit scoring system."""
    
    def __init__(self, db_url: str = DATABASE_URL):
        self.db_url = db_url
        self.test_connection()
    
    def test_connection(self):
        """Test database connection on initialization."""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    print("✅ PostgreSQL database connection successful")
        except Exception as e:
            print(f"❌ PostgreSQL database connection failed: {e}")
            raise
    
    @contextmanager
    def get_connection(self):
        """Get database connection with context manager."""
        conn = None
        try:
            conn = psycopg2.connect(self.db_url)
            conn.autocommit = False
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            raise e
        finally:
            if conn:
                conn.close()
    
    def create_user(self, user_id: str) -> bool:
        """Create a new user if not exists."""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO users (user_id, created_at, last_active) 
                        VALUES (%s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                        ON CONFLICT (user_id) DO NOTHING
                    """, (user_id,))
                    conn.commit()
            return True
        except Exception as e:
            print(f"Error creating user {user_id}: {e}")
            return False
    
    def update_user_activity(self, user_id: str):
        """Update user's last activity timestamp."""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "UPDATE users SET last_active = CURRENT_TIMESTAMP WHERE user_id = %s",
                        (user_id,)
                    )
                    conn.commit()
        except Exception as e:
            print(f"Error updating user activity for {user_id}: {e}")
    
    def create_batch(self, batch_id: str, user_id: str, loan_id: str, total_files: int, file_names: List[str], task_id: str = None) -> bool:
        """Create a new analysis batch."""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # Ensure user exists
                    self.create_user(user_id)
                    
                    cursor.execute("""
                        INSERT INTO batches (batch_id, user_id, loan_id, status, total_files, file_names, task_id, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                    """, (batch_id, user_id, loan_id, 'processing', total_files, json.dumps(file_names), task_id))
                    conn.commit()
            return True
        except Exception as e:
            print(f"Error creating batch {batch_id}: {e}")
            return False
    
    def update_batch_status(self, batch_id: str, status: str, error_message: str = None) -> bool:
        """Update batch status."""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    if status == 'completed':
                        cursor.execute("""
                            UPDATE batches 
                            SET status = %s, completed_at = CURRENT_TIMESTAMP, error_message = %s
                            WHERE batch_id = %s
                        """, (status, error_message, batch_id))
                    else:
                        cursor.execute("""
                            UPDATE batches 
                            SET status = %s, error_message = %s
                            WHERE batch_id = %s
                        """, (status, error_message, batch_id))
                    conn.commit()
                    return cursor.rowcount > 0
        except Exception as e:
            print(f"Error updating batch status for {batch_id}: {e}")
            return False
    
    def get_batch_status(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Get batch status and details."""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT batch_id, user_id, loan_id, status, total_files, file_names, 
                               created_at, completed_at, error_message
                        FROM batches 
                        WHERE batch_id = %s
                    """, (batch_id,))
                    result = cursor.fetchone()
                    
                    if result:
                        batch = dict(result)
                        # Parse JSON file_names
                        if batch['file_names']:
                            batch['file_names'] = json.loads(batch['file_names'])
                        return batch
                    return None
        except Exception as e:
            print(f"Error getting batch status for {batch_id}: {e}")
            return None
    
    def save_analysis_result(self, batch_id: str, user_id: str, final_report: Dict[str, Any], loan_id: str = None) -> Optional[int]:
        """Save the analysis result to PostgreSQL database with all detected assets"""
        print(f"SAVE DEBUG: Starting save_analysis_result for batch {batch_id}")
        print(f"SAVE DEBUG: loan_id = {loan_id}")
        print(f"SAVE DEBUG: final_report keys = {list(final_report.keys())}")
        
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    # Insert analysis result
                    # Extract credit features for easier access
                    credit_features = final_report.get('credit_features', {})
                    summary = final_report.get('summary', {})
                    
                    cursor.execute("""
                        INSERT INTO analysis_results (
                            batch_id, user_id, loan_id, analysis_timestamp, images_with_exif,
                            images_without_exif, total_assets_detected, total_asset_value,
                            asset_diversity_score, location_stability_score, primary_device_model,
                            device_tier_score, exif_verification_rate, credit_features, processing_summary
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING result_id
                    """, (
                        batch_id, user_id, loan_id,
                        final_report.get('analysis_timestamp'),
                        summary.get('images_with_exif', final_report.get('total_images_processed', 0)),
                        summary.get('images_without_exif', 0),
                        final_report.get('total_assets_detected', 0),
                        credit_features.get('total_asset_value', 0.0),
                        credit_features.get('asset_diversity_score', 0),
                        credit_features.get('location_stability_score', 0.0),
                        credit_features.get('primary_device_model'),
                        credit_features.get('device_tier_score', 50),
                        summary.get('exif_verification_rate', '0.0%'),
                        json.dumps(credit_features),
                        json.dumps(final_report.get('summary', {}))
                    ))
                    
                    result_id = cursor.fetchone()[0]
                    print(f"SAVE DEBUG: Main analysis result inserted with result_id {result_id}")
                    
                    # Insert detected assets
                    print(f"SAVE DEBUG: About to insert assets for result_id {result_id}")
                    # The final_report uses 'raw_asset_data' field, not 'detected_assets'
                    try:
                        detected_assets = final_report.get('raw_asset_data', [])
                        print(f"ASSET DEBUG: Found {len(detected_assets)} assets to insert")
                        
                        for i, asset in enumerate(detected_assets):
                            print(f"ASSET DEBUG: Processing asset {i+1}: {asset.get('asset_type')}")
                            # Parse GPS coordinates if they exist
                            gps_lat, gps_lng = None, None
                            gps_coords = asset.get('gps_coordinates')
                            if gps_coords and gps_coords != 'None' and gps_coords is not None:
                                try:
                                    if ',' in str(gps_coords):
                                        lat_str, lng_str = str(gps_coords).split(',')
                                        gps_lat = float(lat_str.strip())
                                        gps_lng = float(lng_str.strip())
                                except (ValueError, AttributeError):
                                    gps_lat, gps_lng = None, None
                            
                            cursor.execute("""
                                INSERT INTO detected_assets (
                                    batch_id, user_id, result_id, asset_type, asset_category,
                                    estimated_value, condition_score, detection_confidence, device_model,
                                    timestamp, gps_latitude, gps_longitude, image_source
                                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """, (
                                batch_id, user_id, result_id,
                                asset.get('asset_type'),
                                asset.get('asset_category'),
                                asset.get('estimated_value'),
                                asset.get('condition_score'),
                                asset.get('detection_confidence'),
                                asset.get('device_model'),
                                asset.get('timestamp'),
                                gps_lat,
                                gps_lng,
                                asset.get('image_source')
                            ))
                            print(f"ASSET DEBUG: Successfully inserted asset {i+1}")
                        
                        print(f"ASSET DEBUG: Completed inserting all {len(detected_assets)} assets")
                    except Exception as e:
                        print(f"ASSET DEBUG: Error in asset insertion: {e}")
                        import traceback
                        traceback.print_exc()
                    
                    conn.commit()
                    return result_id
                    
        except Exception as e:
            print(f"Error saving analysis result for {batch_id}: {e}")
            return None
    
    def get_batch_details(self, batch_id: str, user_id: str = None) -> Optional[Dict[str, Any]]:
        """Get detailed batch information including analysis results."""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    # Get batch info
                    if user_id:
                        cursor.execute("""
                            SELECT * FROM batches WHERE batch_id = %s AND user_id = %s
                        """, (batch_id, user_id))
                    else:
                        cursor.execute("""
                            SELECT * FROM batches WHERE batch_id = %s
                        """, (batch_id,))
                    
                    batch = cursor.fetchone()
                    if not batch:
                        return None
                    
                    batch = dict(batch)
                    
                    # Parse JSON fields
                    if batch['file_names']:
                        batch['file_names'] = json.loads(batch['file_names'])
                    
                    # Get analysis results
                    cursor.execute("""
                        SELECT * FROM analysis_results WHERE batch_id = %s
                    """, (batch_id,))
                    
                    result = cursor.fetchone()
                    if result:
                        result = dict(result)
                        
                        # Parse JSON fields
                        if result['credit_features']:
                            result['credit_features'] = json.loads(result['credit_features'])
                        if result['processing_summary']:
                            result['processing_summary'] = json.loads(result['processing_summary'])
                        
                        # Get detected assets
                        cursor.execute("""
                            SELECT * FROM detected_assets WHERE batch_id = %s AND result_id = %s
                            ORDER BY estimated_value DESC
                        """, (batch_id, result['result_id']))
                        
                        assets = [dict(row) for row in cursor.fetchall()]
                        result['detected_assets'] = assets
                        
                        batch['analysis_result'] = result
                
                return batch
                
        except Exception as e:
            print(f"Error getting batch details for {batch_id}: {e}")
            return None
    
    def get_analysis_result(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """Get clean analysis result for a batch without processing logs."""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT ar.*, b.user_id, b.status 
                        FROM analysis_results ar
                        JOIN batches b ON ar.batch_id = b.batch_id
                        WHERE ar.batch_id = %s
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
                        WHERE batch_id = %s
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
                        'analysis_timestamp': result['analysis_timestamp'].isoformat() if result['analysis_timestamp'] else None,
                        'total_images_processed': (result.get('images_with_exif', 0) or 0) + (result.get('images_without_exif', 0) or 0),
                        'total_assets_detected': result['total_assets_detected'],
                        'credit_features': credit_features,
                        'detected_assets': detected_assets,
                        'summary': {
                            'total_estimated_value': float(result['total_asset_value']) if result['total_asset_value'] else 0.0,
                            'exif_verification_rate': result['exif_verification_rate'],
                            'location_stability_score': float(result['location_stability_score']) if result['location_stability_score'] else 0.0,
                            'primary_device_model': result['primary_device_model'],
                            'device_tier_score': result['device_tier_score']
                        }
                    }
                    
                    return clean_result
        except Exception as e:
            print(f"Error in get_analysis_result: {e}")
            return None
    
    def get_user_batches(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent batches for a user."""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    cursor.execute("""
                        SELECT batch_id, loan_id, status, total_files, created_at, completed_at
                        FROM batches 
                        WHERE user_id = %s 
                        ORDER BY created_at DESC 
                        LIMIT %s
                    """, (user_id, limit))
                    
                    return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error getting user batches for {user_id}: {e}")
            return []
    
    def get_user_statistics(self, user_id: str) -> Dict[str, Any]:
        """Get summary statistics for a user."""
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                    # Get batch counts
                    cursor.execute("""
                        SELECT status, COUNT(*) as count 
                        FROM batches 
                        WHERE user_id = %s 
                        GROUP BY status
                    """, (user_id,))
                    
                    batch_stats = {row['status']: row['count'] for row in cursor.fetchall()}
                    
                    # Get total assets and value
                    cursor.execute("""
                        SELECT COUNT(*) as total_assets, SUM(estimated_value) as total_value
                        FROM detected_assets 
                        WHERE user_id = %s
                    """, (user_id,))
                    
                    asset_result = cursor.fetchone()
                    asset_stats = {
                        'total_assets': asset_result['total_assets'] if asset_result else 0,
                        'total_value': float(asset_result['total_value']) if asset_result and asset_result['total_value'] else 0.0
                    }
                    
                    # Get asset categories
                    cursor.execute("""
                        SELECT asset_category, COUNT(*) as count
                        FROM detected_assets 
                        WHERE user_id = %s 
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
        except Exception as e:
            print(f"Error getting user statistics for {user_id}: {e}")
            return {
                'batch_statistics': {},
                'asset_statistics': {'total_assets': 0, 'total_value': 0.0},
                'asset_categories': {},
                'total_batches': 0,
                'total_assets': 0,
                'total_estimated_value': 0.0
            }

# Create database instance
db = DatabaseManager()

# Global database instance
db = DatabaseManager()
