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
from orion_africa_images.celery_app import celery_app
from orion_africa_images.config import (
    get_asset_category,
    get_mock_asset_value,
    get_mock_condition_score,
    get_phone_tier_score,
    YOLO_MODEL_PATH,
    CONFIDENCE_THRESHOLD
)
from orion_africa_images.log_utils import log_info, log_warning, log_error, log_success, log_debug

def safe_log_value(value):
    """Safely convert a value to string for logging, avoiding binary data."""
    if isinstance(value, bytes):
        return f"<binary data: {len(value)} bytes>"
    elif isinstance(value, str):
        # Check if string contains binary-like content
        try:
            value.encode('ascii')
            return value if len(value) <= 100 else value[:100] + "..."
        except UnicodeEncodeError:
            return f"<non-ascii string: {len(value)} chars>"
    else:
        try:
            str_val = str(value)
            if len(str_val) > 100:
                return str_val[:100] + "..."
            return str_val
        except:
            return f"<unprintable: {type(value).__name__}>"

# Load YOLO model (will be cached after first load)
yolo_model = None

def get_yolo_model():
    """Get or load the YOLO model."""
    global yolo_model
    if yolo_model is None:
        try:
            log_info("Attempting to load YOLO model")
            # Try to load with safe defaults first
            model_path = os.path.abspath(YOLO_MODEL_PATH)
            log_info(f"Loading YOLO model from: {model_path}")
            log_info(f"Model file exists: {os.path.exists(model_path)}")
            
            yolo_model = YOLO(model_path)
            log_success(f"YOLO model loaded successfully from {model_path}")
            
            # Test the model with a simple validation
            log_info(f"YOLO model names sample: {list(yolo_model.names.values())[:10]}")
            
        except Exception as e:
            log_warning(f"Standard YOLO loading failed: {e}")
            try:
                # Fallback: Add safe globals for PyTorch 2.6+ compatibility
                import torch
                log_info("Attempting PyTorch compatibility fix")
                torch.serialization.add_safe_globals([
                    torch.nn.modules.container.Sequential,
                    torch.nn.modules.conv.Conv2d,
                    torch.nn.modules.batchnorm.BatchNorm2d,
                    torch.nn.modules.activation.SiLU,
                    torch.nn.modules.pooling.AdaptiveAvgPool2d,
                    torch.nn.modules.linear.Linear
                ])
                from ultralytics.nn.tasks import DetectionModel
                torch.serialization.add_safe_globals([DetectionModel])
                yolo_model = YOLO(YOLO_MODEL_PATH)
                log_success(f"YOLO model loaded with PyTorch compatibility fix")
            except Exception as e2:
                log_error(f"Failed to load YOLO model even with compatibility fix: {e2}")
                log_warning("Continuing without object detection - EXIF data will still be processed")
                yolo_model = None  # Set to None instead of raising error
                return None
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
    
    log_debug(f"Extracting metadata from: {os.path.basename(image_path)}", image_path=image_path)
    
    try:
        # Try with PIL first using getexif() (modern method)
        with Image.open(image_path) as img:
            exif_data = img.getexif()
            
            if exif_data:
                log_info(f"Found {len(exif_data)} EXIF tags with PIL", image_path=image_path)
                # Debug: Log first few tags to see what's available
                tag_preview = []
                for tag_id, value in list(exif_data.items())[:5]:
                    tag_name = TAGS.get(tag_id, f"Unknown_{tag_id}")
                    safe_value = safe_log_value(value)
                    tag_preview.append(f"{tag_name}={safe_value}")
                log_debug(f"Sample EXIF tags: {', '.join(tag_preview)}", image_path=image_path)
            else:
                log_warning("No EXIF data found with PIL", image_path=image_path)
            
            if exif_data:
                # Extract basic info
                for tag_id, value in exif_data.items():
                    tag = TAGS.get(tag_id, tag_id)
                    
                    log_debug(f"EXIF tag: {tag} = {value}", image_path=image_path)
                    
                    if tag == "Make":
                        metadata["camera_make"] = str(value).strip()
                        log_success(f"Found camera make: {metadata['camera_make']}", image_path=image_path)
                    elif tag == "Model":
                        metadata["camera_model"] = str(value).strip()
                        metadata["device_model"] = str(value).strip()
                        log_success(f"Found device model: {metadata['device_model']}", image_path=image_path)
                    elif tag == "DateTime" or tag == "DateTimeOriginal" or tag == "CreateDate":
                        try:
                            metadata["timestamp"] = datetime.strptime(str(value), "%Y:%m:%d %H:%M:%S").isoformat()
                            log_success(f"Found timestamp: {metadata['timestamp']}", image_path=image_path)
                        except Exception as e:
                            metadata["timestamp"] = str(value)
                            log_warning(f"Raw timestamp format: {metadata['timestamp']} (parse error: {e})", image_path=image_path)
                    elif tag == "GPSInfo":
                        log_debug(f"Found GPS data: {value}", image_path=image_path)
                        gps_coords = extract_gps_coordinates(value)
                        if gps_coords:
                            metadata["gps_coordinates"] = {
                                "latitude": gps_coords[0],
                                "longitude": gps_coords[1]
                            }
                            log_success(f"GPS coordinates: {metadata['gps_coordinates']}", image_path=image_path)
        
        # Fallback to exifread if PIL didn't get everything
        if not metadata["device_model"] or not metadata["gps_coordinates"]:
            log_info("Trying exifread fallback for additional metadata", image_path=image_path)
            with open(image_path, 'rb') as f:
                tags = exifread.process_file(f, details=True)
                
                if tags:
                    log_info(f"Found {len(tags)} exifread tags", image_path=image_path)
                else:
                    log_warning("No exifread tags found", image_path=image_path)
                
                for tag, value in tags.items():
                    safe_value = safe_log_value(value)
                    log_debug(f"exifread tag: {tag} = {safe_value}", image_path=image_path)
                    
                    # Look for camera/device model
                    if not metadata["device_model"]:
                        if "Image Model" in tag or "EXIF LensModel" in tag:
                            metadata["device_model"] = str(value).strip()
                            log_success(f"Found device model via exifread: {metadata['device_model']}", image_path=image_path)
                        elif "Image Make" in tag and not metadata["camera_make"]:
                            metadata["camera_make"] = str(value).strip()
                            log_success(f"Found camera make via exifread: {metadata['camera_make']}", image_path=image_path)
                    
                    # Look for timestamp
                    if not metadata["timestamp"] and ("Image DateTime" in tag or "EXIF DateTimeOriginal" in tag or "Image CreateDate" in tag):
                        try:
                            metadata["timestamp"] = datetime.strptime(str(value), "%Y:%m:%d %H:%M:%S").isoformat()
                            log_success(f"Found timestamp via exifread: {metadata['timestamp']}", image_path=image_path)
                        except Exception as e:
                            metadata["timestamp"] = str(value)
                            log_warning(f"Raw timestamp via exifread: {metadata['timestamp']} (parse error: {e})", image_path=image_path)
                    
    
    except Exception as e:
        log_error(f"Error extracting metadata: {str(e)}", image_path=image_path)
        import traceback
        traceback.print_exc()
    
    # Create a safe version of metadata for logging
    safe_metadata = {}
    for key, value in metadata.items():
        safe_metadata[key] = safe_log_value(value)
    
    log_info(f"Final metadata: {safe_metadata}", image_path=image_path)
    return metadata

def detect_objects(image_path: str) -> List[Dict[str, Any]]:
    """Detect objects in image using YOLO."""
    try:
        log_info("Loading YOLO model", image_path=image_path)
        model = get_yolo_model()
        
        if model is None:
            log_warning("YOLO model not available - skipping object detection", image_path=image_path)
            return []
        
        log_info(f"YOLO model loaded successfully from {YOLO_MODEL_PATH}", image_path=image_path)
        log_info("Running YOLO inference", image_path=image_path)
        
        # Run inference with debug info
        results = model(image_path, conf=CONFIDENCE_THRESHOLD)
        log_success("YOLO inference completed", image_path=image_path)
        
        detected_objects = []
        
        for result in results:
            boxes = result.boxes
            log_debug(f"Result boxes: {boxes}", image_path=image_path)
            
            if boxes is not None:
                log_info(f"Found {len(boxes)} objects", image_path=image_path)
                for i, box in enumerate(boxes):
                    # Get class name
                    class_id = int(box.cls[0])
                    class_name = model.names[class_id]
                    confidence = float(box.conf[0])
                    
                    log_success(f"Detected: {class_name} (confidence: {confidence:.3f})", image_path=image_path)
                    
                    detected_objects.append({
                        "object_name": class_name,
                        "confidence": confidence,
                        "bbox": box.xyxy[0].tolist()  # Bounding box coordinates
                    })
            else:
                log_warning("YOLO returned None for boxes", image_path=image_path)
        
        # Also test with lower confidence to see if anything is being filtered
        if not detected_objects:
            log_info("No objects detected with standard threshold, testing with lower threshold", image_path=image_path)
            try:
                low_conf_results = model(image_path, conf=0.1)
                for result in low_conf_results:
                    if result.boxes is not None:
                        log_info(f"Lower threshold found {len(result.boxes)} objects", image_path=image_path)
                        for box in result.boxes:
                            class_id = int(box.cls[0])
                            class_name = model.names[class_id]
                            confidence = float(box.conf[0])
                            log_info(f"Low conf detection: {class_name} (confidence: {confidence:.3f})", image_path=image_path)
                    else:
                        log_warning("Even with lower threshold, no objects detected", image_path=image_path)
            except Exception as low_conf_error:
                log_error(f"Low confidence test failed: {low_conf_error}", image_path=image_path)
        
        log_info(f"Total objects detected: {len(detected_objects)}", image_path=image_path)
        return detected_objects
    
    except Exception as e:
        log_error(f"Error detecting objects: {str(e)}", image_path=image_path)
        import traceback
        traceback.print_exc()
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
    task_id = self.request.id
    image_name = os.path.basename(image_path)
    
    try:
        log_info(f"Starting image processing for: {image_name}", task_id=task_id, image_path=image_path)
        
        # Ensure we have an absolute path that exists
        if not os.path.isabs(image_path):
            # If relative path, try resolving from different base directories
            possible_paths = [
                image_path,  # Try as-is first
                os.path.join(os.getcwd(), image_path),  # From current working directory
                os.path.abspath(image_path),  # Absolute resolution
            ]
            
            for test_path in possible_paths:
                if os.path.exists(test_path):
                    image_path = test_path
                    log_info(f"Resolved image path to: {image_path}", task_id=task_id, image_path=image_path)
                    break
        
        # Debug: Check working directory and file existence
        current_dir = os.getcwd()
        file_exists = os.path.exists(image_path)
        log_debug(f"Celery worker working directory: {current_dir}", task_id=task_id, image_path=image_path)
        log_debug(f"Image file exists: {file_exists}", task_id=task_id, image_path=image_path)
        log_debug(f"Final image path: {image_path}", task_id=task_id, image_path=image_path)
        
        if not file_exists:
            log_error(f"Image file not found at path: {image_path}", task_id=task_id, image_path=image_path)
            log_error(f"Working directory: {current_dir}", task_id=task_id, image_path=image_path)
            raise FileNotFoundError(f"Image file not found: {image_path}")
        
        # Update task state
        try:
            self.update_state(state='PROGRESS', meta={'status': 'Extracting metadata'})
        except (ValueError, AttributeError):
            # Handle test execution where task_id might be None
            log_debug("Skipping update_state (test mode)", task_id=task_id, image_path=image_path)
        
        # Extract metadata
        metadata = extract_metadata(image_path)
        
        # Check if EXIF data is present - require at least one of these for authenticity
        has_exif_data = any([
            metadata.get("device_model"),
            metadata.get("camera_make"),
            metadata.get("timestamp"),
            metadata.get("gps_coordinates")
        ])
        
        # Log what EXIF data was found
        exif_fields_found = []
        if metadata.get("device_model"):
            exif_fields_found.append("device_model")
        if metadata.get("camera_make"):
            exif_fields_found.append("camera_make")
        if metadata.get("timestamp"):
            exif_fields_found.append("timestamp")
        if metadata.get("gps_coordinates"):
            exif_fields_found.append("gps_coordinates")
        
        log_info(f"EXIF data present: {has_exif_data}", task_id=task_id, image_path=image_path)
        if exif_fields_found:
            log_success(f"EXIF fields found: {', '.join(exif_fields_found)}", task_id=task_id, image_path=image_path)
        else:
            log_warning("No EXIF fields found", task_id=task_id, image_path=image_path)
        
        if not has_exif_data:
            log_error(f"No EXIF data found - skipping asset valuation for authenticity", task_id=task_id, image_path=image_path)
            log_warning("Required EXIF fields missing: device_model, camera_make, timestamp, gps_coordinates", task_id=task_id, image_path=image_path)
            return []  # Return empty list - no assets valued without EXIF proof
        
        # Update task state
        try:
            self.update_state(state='PROGRESS', meta={'status': 'Detecting objects'})
        except (ValueError, AttributeError):
            log_debug("Skipping update_state (test mode)", task_id=task_id, image_path=image_path)
        
        # Detect objects
        detected_objects = detect_objects(image_path)
        
        if not detected_objects:
            log_warning(f"No objects detected", task_id=task_id, image_path=image_path)
            return []
        
        # Update task state
        try:
            self.update_state(state='PROGRESS', meta={'status': 'Counting assets'})
        except (ValueError, AttributeError):
            log_debug("Skipping update_state (test mode)", task_id=task_id, image_path=image_path)
        
        # Count assets
        asset_counts = count_assets(detected_objects)
        log_info(f"Asset counts: {asset_counts}", task_id=task_id, image_path=image_path)
        
        # Update task state
        try:
            self.update_state(state='PROGRESS', meta={'status': 'Structuring data'})
        except (ValueError, AttributeError):
            log_debug("Skipping update_state (test mode)", task_id=task_id, image_path=image_path)
        
        # Create structured asset records (only if EXIF data exists)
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
                
                # Metadata from image (verified to exist)
                "gps_coordinates": metadata.get("gps_coordinates"),
                "device_model": metadata.get("device_model"),
                "timestamp": metadata.get("timestamp"),
                "camera_make": metadata.get("camera_make"),
                "camera_model": metadata.get("camera_model"),
                
                # Source information
                "image_source": os.path.basename(image_path),
                "detection_confidence": max([obj["confidence"] for obj in detected_objects if obj["object_name"] == object_name]),
                "exif_verified": True,  # Flag indicating EXIF data was present
            }
            
            asset_records.append(asset_record)
            log_success(f"Valued asset: {object_name} = ${asset_record['estimated_value']} (EXIF verified)", task_id=task_id, image_path=image_path)
        
        log_success(f"Processing complete - {len(asset_records)} assets valued", task_id=task_id, image_path=image_path)
        
        return asset_records
    
    except Exception as e:
        log_error(f"Processing failed: {str(e)}", task_id=task_id, image_path=image_path)
        # Update task state with error
        try:
            self.update_state(
                state='FAILURE',
                meta={'status': 'Failed', 'error': str(e)}
            )
        except (ValueError, AttributeError):
            log_debug("Skipping update_state (test mode)", task_id=task_id, image_path=image_path)
        raise e
