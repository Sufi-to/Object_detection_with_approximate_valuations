"""
Configuration module for the image analysis microservice.
Contains all business logic mappings and system settings.
"""
import os
import random
from typing import Dict, List, Tuple

# Environment-based Configuration
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "10485760"))  # 10MB default
ALLOWED_EXTENSIONS = os.getenv("ALLOWED_EXTENSIONS", ".jpg,.jpeg,.png,.gif,.bmp,.webp").split(",")

# Redis/Celery Configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", REDIS_URL)
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", REDIS_URL)

# Asset Category Mappings
ASSET_CATEGORIES = {
    # Transport
    "car": "Transport",
    "truck": "Transport",
    "bus": "Transport",
    "motorcycle": "Transport",
    "bicycle": "Transport",
    
    # Livestock
    "cow": "Livestock",
    "horse": "Livestock",
    "sheep": "Livestock",
    "dog": "Livestock",
    "cat": "Livestock",
    
    # Electronics
    "tv": "Electronics",
    "laptop": "Electronics",
    "cell phone": "Electronics",
    "refrigerator": "Electronics",
    "microwave": "Electronics",
    "oven": "Electronics",
    
    # Furniture
    "chair": "Furniture",
    "couch": "Furniture",
    "bed": "Furniture",
    "dining table": "Furniture",
    
    # Appliances
    "washing machine": "Appliances",
    "dishwasher": "Appliances",
    "air conditioner": "Appliances",
    
    # Agriculture
    "tractor": "Agriculture",
    "plow": "Agriculture",
    
    # Property/Buildings
    "house": "Property",
    "building": "Property",
    
    # Tools
    "hammer": "Tools",
    "screwdriver": "Tools",
    "wrench": "Tools",
}

# Mock Asset Value Ranges (in USD)
ASSET_VALUE_RANGES = {
    # Transport
    "car": (2000, 15000),
    "truck": (5000, 25000),
    "bus": (8000, 30000),
    "motorcycle": (500, 3000),
    "bicycle": (50, 500),
    
    # Livestock
    "cow": (300, 800),
    "horse": (500, 2000),
    "sheep": (100, 300),
    "dog": (50, 500),
    "cat": (20, 200),
    
    # Electronics
    "tv": (200, 1500),
    "laptop": (300, 2000),
    "cell phone": (100, 1200),
    "refrigerator": (300, 1200),
    "microwave": (50, 300),
    "oven": (200, 800),
    
    # Furniture
    "chair": (20, 200),
    "couch": (200, 1500),
    "bed": (100, 800),
    "dining table": (100, 600),
    
    # Appliances
    "washing machine": (200, 800),
    "dishwasher": (300, 1000),
    "air conditioner": (200, 1200),
    
    # Agriculture
    "tractor": (5000, 20000),
    "plow": (500, 2000),
    
    # Property/Buildings
    "house": (10000, 100000),
    "building": (20000, 500000),
    
    # Tools
    "hammer": (10, 50),
    "screwdriver": (5, 30),
    "wrench": (10, 40),
}

# Phone Brand Tier Scores (for asset_to_device_ratio calculation)
PHONE_TIER_SCORES = {
    # Premium Tier
    "iphone": 100,
    "samsung galaxy s": 95,
    "samsung galaxy note": 95,
    "google pixel": 90,
    "huawei p": 85,
    "oneplus": 85,
    
    # Mid Tier
    "samsung galaxy a": 70,
    "xiaomi": 65,
    "oppo": 60,
    "vivo": 60,
    "realme": 55,
    "motorola": 55,
    
    # Budget Tier
    "tecno": 40,
    "infinix": 40,
    "itel": 30,
    "nokia": 35,
    "alcatel": 30,
    
    # Default for unknown devices
    "unknown": 50,
}

# Redis Configuration
REDIS_URL = "redis://localhost:6379/0"

# YOLO Model Configuration
YOLO_MODEL_PATH = "yolov8n.pt"  # Will download automatically if not present
CONFIDENCE_THRESHOLD = 0.5

# Detection Settings
CONFIDENCE_THRESHOLD = 0.5

def get_asset_category(object_name: str) -> str:
    """Get the category for a detected object."""
    return ASSET_CATEGORIES.get(object_name.lower(), "Other")

def get_mock_asset_value(object_name: str) -> float:
    """Get a random mock value for an asset within its defined range."""
    if object_name.lower() in ASSET_VALUE_RANGES:
        min_val, max_val = ASSET_VALUE_RANGES[object_name.lower()]
        return round(random.uniform(min_val, max_val), 2)
    return round(random.uniform(50, 500), 2)  # Default range for unknown objects

def get_phone_tier_score(device_model: str) -> int:
    """Get the tier score for a phone based on its model."""
    if not device_model:
        return PHONE_TIER_SCORES["unknown"]
    
    device_lower = device_model.lower()
    
    # Check for exact matches first
    for brand, score in PHONE_TIER_SCORES.items():
        if brand in device_lower:
            return score
    
    # Default score for unknown devices
    return PHONE_TIER_SCORES["unknown"]

def get_mock_condition_score() -> float:
    """Generate a random condition score between 1-10."""
    return round(random.uniform(5.0, 9.5), 1)
