"""
Image processing worker.
Handles the analysis of individual images using YOLO object detection
and EXIF metadata extraction.
"""
import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import exifread
from ultralytics import YOLO
import numpy as np
from celery_app import celery_app
from config import (
    get_asset_category,
    get_mock_asset_value,
    get_mock_condition_score,
    get_phone_tier_score,
    YOLO_MODEL_PATH,
    CONFIDENCE_THRESHOLD
)

# Load YOLO model (will be cached after first load)
yolo_model = None

def get_yolo_model():
    """Get or load the YOLO model."""
    global yolo_model
    if yolo_model is None:
        yolo_model = YOLO(YOLO_MODEL_PATH)
    return yolo_model

def extract_gps_coordinates(gps_info: Dict) -> Optional[Tuple[float, float]]:
    """Extract GPS coordinates from EXIF GPS info."""
    try:
        def convert_to_degrees(value):
            """Convert GPS coordinates to decimal degrees."""
            d, m, s = value
            return d + (m / 60.0) + (s / 3600.0)
        
        lat = gps_info.get('GPSLatitude')
        lat_ref = gps_info.get('GPSLatitudeRef')
        lon = gps_info.get('GPSLongitude')
        lon_ref = gps_info.get('GPSLongitudeRef')
        
        if lat and lon and lat_ref and lon_ref:
            latitude = convert_to_degrees(lat)
            longitude = convert_to_degrees(lon)
            
            if lat_ref != 'N':
                latitude = -latitude
            if lon_ref != 'E':
                longitude = -longitude
                
            return (latitude, longitude)
    except Exception as e:
        print(f"Error extracting GPS coordinates: {e}")
    
    return None

def extract_metadata(image_path: str) -> Dict[str, Any]:
    """Extract EXIF metadata from image."""
    metadata = {
        "gps_coordinates": None,
        "device_model": None,
        "timestamp": None,
        "camera_make": None,
        "camera_model": None,
    }
    
    try:
        # Try with PIL first
        with Image.open(image_path) as img:
            exif_data = img._getexif()
            
            if exif_data:
                # Extract basic info
                for tag_id, value in exif_data.items():
                    tag = TAGS.get(tag_id, tag_id)
                    
                    if tag == "Make":
                        metadata["camera_make"] = str(value)
                    elif tag == "Model":
                        metadata["camera_model"] = str(value)
                        metadata["device_model"] = str(value)
                    elif tag == "DateTime":
                        try:
                            metadata["timestamp"] = datetime.strptime(str(value), "%Y:%m:%d %H:%M:%S").isoformat()
                        except:
                            metadata["timestamp"] = str(value)
                    elif tag == "GPSInfo":
                        gps_coords = extract_gps_coordinates(value)
                        if gps_coords:
                            metadata["gps_coordinates"] = {
                                "latitude": gps_coords[0],
                                "longitude": gps_coords[1]
                            }
        
        # Fallback to exifread if PIL didn't get everything
        if not metadata["device_model"] or not metadata["gps_coordinates"]:
            with open(image_path, 'rb') as f:
                tags = exifread.process_file(f)
                
                for tag, value in tags.items():
                    if 'GPS' in tag and not metadata["gps_coordinates"]:
                        # Try to extract GPS with exifread
                        pass  # GPS extraction with exifread is more complex
                    
                    if not metadata["device_model"] and "Image Model" in tag:
                        metadata["device_model"] = str(value)
    
    except Exception as e:
        print(f"Error extracting metadata from {image_path}: {e}")
    
    return metadata

def detect_objects(image_path: str) -> List[Dict[str, Any]]:
    """Detect objects in image using YOLO."""
    try:
        model = get_yolo_model()
        results = model(image_path, conf=CONFIDENCE_THRESHOLD)
        
        detected_objects = []
        
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    # Get class name
                    class_id = int(box.cls[0])
                    class_name = model.names[class_id]
                    confidence = float(box.conf[0])
                    
                    detected_objects.append({
                        "object_name": class_name,
                        "confidence": confidence,
                        "bbox": box.xyxy[0].tolist()  # Bounding box coordinates
                    })
        
        return detected_objects
    
    except Exception as e:
        print(f"Error detecting objects in {image_path}: {e}")
        return []

def count_assets(detected_objects: List[Dict]) -> Dict[str, int]:
    """Count occurrences of each detected object type."""
    asset_counts = {}
    
    for obj in detected_objects:
        object_name = obj["object_name"]
        if object_name in asset_counts:
            asset_counts[object_name] += 1
        else:
            asset_counts[object_name] = 1
    
    return asset_counts

@celery_app.task(bind=True)
def process_image(self, image_path: str) -> List[Dict[str, Any]]:
    """
    Process a single image and return structured asset data.
    
    Args:
        image_path: Path to the image file
        
    Returns:
        List of asset records with metadata
    """
    try:
        # Update task state
        self.update_state(state='PROGRESS', meta={'status': 'Extracting metadata'})
        
        # Extract metadata
        metadata = extract_metadata(image_path)
        
        # Update task state
        self.update_state(state='PROGRESS', meta={'status': 'Detecting objects'})
        
        # Detect objects
        detected_objects = detect_objects(image_path)
        
        # Update task state
        self.update_state(state='PROGRESS', meta={'status': 'Counting assets'})
        
        # Count assets
        asset_counts = count_assets(detected_objects)
        
        # Update task state
        self.update_state(state='PROGRESS', meta={'status': 'Structuring data'})
        
        # Create structured asset records
        asset_records = []
        
        for object_name, count in asset_counts.items():
            # Create base record for this asset type
            asset_record = {
                # Asset information
                "asset_type": object_name,
                "asset_count": count,
                "asset_category": get_asset_category(object_name),
                "condition_score": get_mock_condition_score(),
                "estimated_value": get_mock_asset_value(object_name) * count,
                
                # Metadata from image
                "gps_coordinates": metadata.get("gps_coordinates"),
                "device_model": metadata.get("device_model"),
                "timestamp": metadata.get("timestamp"),
                "camera_make": metadata.get("camera_make"),
                "camera_model": metadata.get("camera_model"),
                
                # Source information
                "source_image": os.path.basename(image_path),
                "detection_confidence": max([obj["confidence"] for obj in detected_objects if obj["object_name"] == object_name]),
            }
            
            asset_records.append(asset_record)
        
        # Update task state
        self.update_state(state='SUCCESS', meta={'status': 'Complete', 'assets_found': len(asset_records)})
        
        return asset_records
    
    except Exception as e:
        # Update task state with error
        self.update_state(
            state='FAILURE',
            meta={'status': 'Failed', 'error': str(e)}
        )
        raise e
