"""
Report generator worker.
Aggregates results from all image processing tasks and generates
the final credit scoring features report.
"""
import json
import statistics
from datetime import datetime
from typing import List, Dict, Any, Set
from collections import defaultdict
from orion_africa_images.celery_app import celery_app
from orion_africa_images.config import get_phone_tier_score
from orion_africa_images.log_utils import get_batch_logs, clear_batch_logs, log_info, log_success, log_error, log_warning
from orion_africa_images.database_postgres import db

@celery_app.task(bind=True)
def generate_final_report(self, all_asset_records: List[List[Dict[str, Any]]], batch_id: str, user_id: str = None) -> Dict[str, Any]:
    """
    Generate the final analysis report from all processed images.
    
    Args:
        all_asset_records: List of asset record lists from each image
        batch_id: Unique identifier for this batch
        user_id: User who owns this batch
        
    Returns:
        Final JSON report with all calculated features and processing logs
    """
    try:
        log_info(f"Generating final report for batch: {batch_id}")
        
        # Debug: Log what we received
        log_info(f"Received all_asset_records type: {type(all_asset_records)}")
        log_info(f"Received all_asset_records content: {all_asset_records}")
        
        # Validate input type
        if isinstance(all_asset_records, str):
            log_error(f"Received string instead of list: {all_asset_records}")
            raise ValueError("Expected list of asset records, got string")
        
        if not isinstance(all_asset_records, list):
            log_error(f"Expected list, got {type(all_asset_records)}: {all_asset_records}")
            raise ValueError(f"Expected list of asset records, got {type(all_asset_records)}")
        
        # Update task state
        try:
            self.update_state(state='PROGRESS', meta={'status': 'Consolidating data'})
        except (ValueError, AttributeError):
            log_info("Skipping update_state (test mode)")
        
        # Get all processing logs from workers
        processing_logs = get_batch_logs()
        log_info(f"Collected {len(processing_logs)} log entries from workers")
        
        # Flatten all asset records into a single list
        consolidated_assets = []
        images_with_exif = 0
        images_without_exif = 0
        
        for i, image_assets in enumerate(all_asset_records):
            log_info(f"Processing image {i}: type={type(image_assets)}, content={image_assets}")
            
            # Handle different data types that might be returned
            if isinstance(image_assets, str):
                log_warning(f"Image {i} returned string instead of list: {image_assets}")
                images_without_exif += 1
                continue
            elif isinstance(image_assets, Exception):
                log_warning(f"Image {i} returned exception: {image_assets}")
                images_without_exif += 1
                continue
            elif isinstance(image_assets, dict):
                log_warning(f"Image {i} returned dict instead of list: {image_assets}")
                # Try to convert single dict to list
                if image_assets.get('asset_type'):
                    consolidated_assets.append(image_assets)
                    images_with_exif += 1
                else:
                    images_without_exif += 1
                continue
            elif image_assets and isinstance(image_assets, list):
                # Check if all items in the list are valid dictionaries
                valid_assets = []
                for asset in image_assets:
                    if isinstance(asset, dict) and asset.get('asset_type'):
                        valid_assets.append(asset)
                    else:
                        log_warning(f"Invalid asset in list: {type(asset)} - {asset}")
                
                if valid_assets:
                    consolidated_assets.extend(valid_assets)
                    images_with_exif += 1
                else:
                    images_without_exif += 1
            else:  # Empty list or None means no EXIF data, so no assets valued
                images_without_exif += 1
        
        log_info(f"Processing results: {images_with_exif} images with EXIF, {images_without_exif} without EXIF")
        log_info(f"Total assets from EXIF-verified images: {len(consolidated_assets)}")
        
        # Update task state
        try:
            self.update_state(state='PROGRESS', meta={'status': 'Calculating features'})
        except (ValueError, AttributeError):
            log_info("Skipping update_state (test mode)")
        
        # Calculate all features
        features = calculate_all_features(consolidated_assets)
        
        # Update task state
        try:
            self.update_state(state='PROGRESS', meta={'status': 'Formatting report'})
        except (ValueError, AttributeError):
            log_info("Skipping update_state (test mode)")
        
        # Organize logs by image for better readability
        logs_by_image = {}
        general_logs = []
        
        for log_entry in processing_logs:
            if log_entry.get('image_path'):
                image_name = log_entry['image_path'].split('/')[-1] if '/' in log_entry['image_path'] else log_entry['image_path']
                if image_name not in logs_by_image:
                    logs_by_image[image_name] = []
                logs_by_image[image_name].append(log_entry)
            else:
                general_logs.append(log_entry)
        
        # Create the final report structure
        final_report = {
            "batch_id": batch_id,
            "analysis_timestamp": datetime.utcnow().isoformat(),
            "total_images_processed": len(all_asset_records),
            "images_with_exif_data": images_with_exif,
            "images_without_exif_data": images_without_exif,
            "total_assets_detected": len(consolidated_assets),
            
            # Credit scoring features
            "credit_features": features,
            
            # Raw asset data (optional, for debugging)
            "raw_asset_data": consolidated_assets,
            
            # Processing logs from workers
            "processing_logs": {
                "total_log_entries": len(processing_logs),
                "logs_by_image": logs_by_image,
                "general_logs": general_logs,
                "log_summary": {
                    "info_count": len([log for log in processing_logs if log.get('level') == 'INFO']),
                    "warning_count": len([log for log in processing_logs if log.get('level') == 'WARNING']),
                    "error_count": len([log for log in processing_logs if log.get('level') == 'ERROR']),
                    "success_count": len([log for log in processing_logs if log.get('level') == 'SUCCESS']),
                    "debug_count": len([log for log in processing_logs if log.get('level') == 'DEBUG'])
                }
            },
            
            # Summary statistics
            "summary": {
                "unique_asset_types": len(set(asset["asset_type"] for asset in consolidated_assets)) if consolidated_assets else 0,
                "asset_categories_found": list(set(asset["asset_category"] for asset in consolidated_assets)) if consolidated_assets else [],
                "total_estimated_value": features["total_asset_value"],
                "has_location_data": any(asset.get("gps_coordinates") for asset in consolidated_assets) if consolidated_assets else False,
                "devices_detected": list(set(filter(None, [asset.get("device_model") for asset in consolidated_assets]))) if consolidated_assets else [],
                "exif_verification_rate": f"{(images_with_exif / len(all_asset_records) * 100):.1f}%" if all_asset_records else "0.0%",
                "authenticity_verification": {
                    "images_with_exif": images_with_exif,
                    "images_without_exif": images_without_exif,
                    "evaluation_policy": "Asset evaluation requires EXIF metadata for authenticity verification",
                    "note": f"{images_without_exif} images excluded from asset evaluation due to missing EXIF data" if images_without_exif > 0 else "All images passed EXIF verification"
                }
            }
        }
        
        # Update task state
        try:
            self.update_state(state='SUCCESS', meta={'status': 'Report generated', 'total_value': features["total_asset_value"]})
        except (ValueError, AttributeError):
            log_info("Skipping update_state (test mode)")
        
        log_success(f"Final report generated successfully - Total value: ${features['total_asset_value']}")
        
        # Save results to database if user_id is provided
        # NOTE: Database saving is now handled by the API layer with proper loan_id
        # if user_id:
        #     try:
        #         result_id = db.save_analysis_result(batch_id, user_id, final_report)
        #         if result_id:
        #             log_info(f"Analysis result saved to database with ID: {result_id}")
        #             # Update batch status to completed
        #             db.update_batch_status(batch_id, 'completed')
        #         else:
        #             log_info("Failed to save analysis result to database")
        #     except Exception as e:
        #         log_info(f"Error saving to database: {str(e)}")
        
        # Clear the logs for the next batch
        clear_batch_logs()
        
        return final_report
    
    except Exception as e:
        log_error(f"Report generation failed: {str(e)}")
        
        # Update batch status to failed if user_id is provided
        if user_id:
            try:
                db.update_batch_status(batch_id, 'failed', str(e))
            except Exception as db_error:
                log_error(f"Failed to update batch status in database: {db_error}")
        
        # Create a minimal error report instead of failing completely
        error_report = {
            "batch_id": batch_id,
            "analysis_timestamp": datetime.utcnow().isoformat(),
            "status": "error",
            "error_message": str(e),
            "total_images_processed": len(all_asset_records) if all_asset_records else 0,
            "images_with_exif_data": 0,
            "images_without_exif_data": 0,
            "total_assets_detected": 0,
            "credit_features": get_empty_features(),
            "raw_asset_data": [],
            "processing_logs": {
                "total_log_entries": 0,
                "logs_by_image": {},
                "general_logs": [],
                "log_summary": {
                    "info_count": 0,
                    "warning_count": 0,
                    "error_count": 1,
                    "success_count": 0,
                    "debug_count": 0
                }
            },
            "summary": {
                "unique_asset_types": 0,
                "asset_categories_found": [],
                "total_estimated_value": 0,
                "has_location_data": False,
                "devices_detected": [],
                "exif_verification_rate": "0.0%",
                "authenticity_verification": {
                    "images_with_exif": 0,
                    "images_without_exif": 0,
                    "evaluation_policy": "Asset evaluation requires EXIF metadata for authenticity verification",
                    "note": f"Report generation failed: {str(e)}"
                }
            }
        }
        
        # For Celery compatibility, we should raise the exception rather than update_state with complex meta
        # The error_report can be returned through the exception mechanism
        log_error(f"Raising exception for Celery: {str(e)}")
        raise Exception(f"Report generation failed: {str(e)}")

def calculate_all_features(assets: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate all credit scoring features from consolidated asset data."""
    
    if not assets:
        return get_empty_features()
    
    # Validate that all assets are dictionaries
    valid_assets = []
    for i, asset in enumerate(assets):
        if isinstance(asset, dict):
            valid_assets.append(asset)
        else:
            log_warning(f"Skipping invalid asset at index {i}: {type(asset)} - {asset}")
    
    if not valid_assets:
        log_warning("No valid assets found after filtering")
        return get_empty_features()
    
    log_info(f"Processing {len(valid_assets)} valid assets out of {len(assets)} total")
    
    features = {}
    
    # 1. Total Asset Value
    total_value = 0
    for asset in valid_assets:
        try:
            value = asset.get("estimated_value", 0)
            if isinstance(value, (int, float)):
                total_value += value
            else:
                log_warning(f"Invalid estimated_value type: {type(value)} - {value}")
        except Exception as e:
            log_warning(f"Error processing asset value: {e}")
    
    features["total_asset_value"] = total_value
    
    # 2. Asset Diversity Score (number of unique asset types)
    unique_assets = set()
    for asset in valid_assets:
        try:
            asset_type = asset.get("asset_type", "unknown")
            if isinstance(asset_type, str):
                unique_assets.add(asset_type)
        except Exception as e:
            log_warning(f"Error processing asset type: {e}")
    
    features["asset_diversity_score"] = len(unique_assets)
    
    # 3. Asset Category Analysis
    categories = []
    for asset in valid_assets:
        try:
            category = asset.get("asset_category", "Other")
            if isinstance(category, str):
                categories.append(category)
        except Exception as e:
            log_warning(f"Error processing asset category: {e}")
    
    category_counts = defaultdict(int)
    for category in categories:
        category_counts[category] += 1
    
    features["asset_categories"] = dict(category_counts)
    
    # 4. Transport Asset Indicator
    features["has_transport_asset"] = "Transport" in categories
    
    # 5. Electronics Asset Indicator
    features["has_electronics_asset"] = "Electronics" in categories
    
    # 6. Livestock Asset Indicator
    features["has_livestock_asset"] = "Livestock" in categories
    
    # 7. Property Asset Indicator
    features["has_property_asset"] = "Property" in categories
    
    # 8. High-Value Asset Indicator (assets worth > $1000)
    high_value_assets = []
    for asset in valid_assets:
        try:
            value = asset.get("estimated_value", 0)
            if isinstance(value, (int, float)) and value > 1000:
                high_value_assets.append(asset)
        except Exception as e:
            log_warning(f"Error processing high-value asset: {e}")
    
    features["has_high_value_assets"] = len(high_value_assets) > 0
    features["high_value_asset_count"] = len(high_value_assets)
    
    # 9. Asset Condition Score (average)
    condition_scores = []
    for asset in valid_assets:
        try:
            score = asset.get("condition_score")
            if score and isinstance(score, (int, float)):
                condition_scores.append(score)
        except Exception as e:
            log_warning(f"Error processing condition score: {e}")
    
    features["average_asset_condition"] = round(statistics.mean(condition_scores), 2) if condition_scores else 0
    
    # 10. Location Stability Score
    features["location_stability_score"] = calculate_location_stability(valid_assets)
    
    # 11. Device Analysis
    device_info = analyze_devices(valid_assets)
    features.update(device_info)
    
    # 12. Asset to Device Ratio
    device_tier_score = device_info.get("primary_device_tier_score", 50)
    if device_tier_score > 0:
        features["asset_to_device_ratio"] = round(features["total_asset_value"] / device_tier_score, 2)
    else:
        features["asset_to_device_ratio"] = 0
    
    # 13. Temporal Analysis
    features.update(analyze_temporal_patterns(valid_assets))
    
    # 14. Asset Concentration (Gini-like coefficient)
    features["asset_concentration_score"] = calculate_asset_concentration(valid_assets)
    
    # 15. Detection Confidence Score
    confidence_scores = []
    for asset in valid_assets:
        try:
            confidence = asset.get("detection_confidence")
            if confidence and isinstance(confidence, (int, float)):
                confidence_scores.append(confidence)
        except Exception as e:
            log_warning(f"Error processing detection confidence: {e}")
    
    features["average_detection_confidence"] = round(statistics.mean(confidence_scores), 3) if confidence_scores else 0
    
    return features

def get_empty_features() -> Dict[str, Any]:
    """Return empty/default features when no assets are found."""
    return {
        "total_asset_value": 0,
        "asset_diversity_score": 0,
        "asset_categories": {},
        "has_transport_asset": False,
        "has_electronics_asset": False,
        "has_livestock_asset": False,
        "has_property_asset": False,
        "has_high_value_assets": False,
        "high_value_asset_count": 0,
        "average_asset_condition": 0,
        "location_stability_score": 0,
        "primary_device_model": None,
        "primary_device_tier_score": 50,
        "unique_devices_count": 0,
        "asset_to_device_ratio": 0,
        "image_span_days": 0,
        "images_per_day": 0,
        "has_recent_images": False,
        "asset_concentration_score": 0,
        "average_detection_confidence": 0,
    }

def calculate_location_stability(assets: List[Dict[str, Any]]) -> float:
    """Calculate location stability score based on GPS coordinate variance."""
    gps_coords = []
    
    for asset in assets:
        coords = asset.get("gps_coordinates")
        if coords and isinstance(coords, dict):
            lat = coords.get("latitude")
            lon = coords.get("longitude")
            if lat is not None and lon is not None:
                gps_coords.append((lat, lon))
    
    if len(gps_coords) < 2:
        return 10.0  # Maximum stability if 0-1 locations
    
    # Calculate variance in coordinates
    lats = [coord[0] for coord in gps_coords]
    lons = [coord[1] for coord in gps_coords]
    
    lat_variance = statistics.variance(lats) if len(lats) > 1 else 0
    lon_variance = statistics.variance(lons) if len(lons) > 1 else 0
    
    # Convert variance to a stability score (0-10, higher is more stable)
    # Lower variance = higher stability
    total_variance = lat_variance + lon_variance
    
    # Normalize to 0-10 scale (this is a simplified approach)
    stability_score = max(0, 10 - (total_variance * 1000))  # Scale factor might need adjustment
    
    return round(min(10, stability_score), 2)

def analyze_devices(assets: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze device information from assets."""
    device_models = [asset.get("device_model") for asset in assets if asset.get("device_model")]
    
    if not device_models:
        return {
            "primary_device_model": None,
            "primary_device_tier_score": 50,  # Default score
            "unique_devices_count": 0,
        }
    
    # Count device occurrences
    device_counts = defaultdict(int)
    for device in device_models:
        device_counts[device] += 1
    
    # Find most common device
    primary_device = max(device_counts, key=device_counts.get)
    
    return {
        "primary_device_model": primary_device,
        "primary_device_tier_score": get_phone_tier_score(primary_device),
        "unique_devices_count": len(set(device_models)),
    }

def analyze_temporal_patterns(assets: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze temporal patterns in the images."""
    timestamps = []
    
    for asset in assets:
        timestamp_str = asset.get("timestamp")
        if timestamp_str:
            try:
                # Try to parse ISO format first
                if 'T' in timestamp_str:
                    timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                else:
                    # Try other common formats
                    timestamp = datetime.strptime(timestamp_str, "%Y:%m:%d %H:%M:%S")
                timestamps.append(timestamp)
            except:
                continue
    
    if not timestamps:
        return {
            "image_span_days": 0,
            "images_per_day": 0,
            "has_recent_images": False,
        }
    
    # Sort timestamps
    timestamps.sort()
    
    # Calculate span
    span = (timestamps[-1] - timestamps[0]).days if len(timestamps) > 1 else 0
    
    # Images per day
    images_per_day = len(timestamps) / max(1, span) if span > 0 else len(timestamps)
    
    # Check if any images are recent (within last 30 days)
    now = datetime.now()
    recent_threshold = now.replace(day=now.day-30) if now.day > 30 else now.replace(month=now.month-1)
    has_recent = any(ts > recent_threshold for ts in timestamps)
    
    return {
        "image_span_days": span,
        "images_per_day": round(images_per_day, 2),
        "has_recent_images": has_recent,
    }

def calculate_asset_concentration(assets: List[Dict[str, Any]]) -> float:
    """Calculate how concentrated the asset values are (wealth distribution)."""
    values = [asset.get("estimated_value", 0) for asset in assets]
    
    if not values or sum(values) == 0:
        return 0
    
    # Sort values in descending order
    values.sort(reverse=True)
    total_value = sum(values)
    
    # Calculate what percentage the top asset represents
    top_asset_percentage = (values[0] / total_value) * 100 if values else 0
    
    # Higher concentration = higher score (0-100)
    return round(top_asset_percentage, 2)
