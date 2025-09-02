"""
Pydantic models for API request/response validation.
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime

class CreateBatchRequest(BaseModel):
    """Request model for creating a new analysis batch."""
    user_id: str = Field(..., description="Unique identifier for the user")

class BatchStatusResponse(BaseModel):
    """Response model for batch status updates."""
    batch_id: str
    user_id: str
    status: str
    total_files: int
    completed_files: int
    progress_percentage: float
    estimated_completion_time: str
    loan_id: str

class DetectedAsset(BaseModel):
    """Model for a detected asset."""
    asset_id: int
    asset_type: str
    asset_category: str
    estimated_value: Optional[float]
    condition_score: Optional[float]
    detection_confidence: Optional[float]
    device_model: Optional[str]
    timestamp: Optional[str]
    gps_latitude: Optional[float]
    gps_longitude: Optional[float]
    image_source: Optional[str]

class CreditFeatures(BaseModel):
    """Model for credit scoring features."""
    total_asset_value: float
    asset_diversity_score: int
    asset_categories: Dict[str, int]
    has_transport_asset: bool
    has_electronics_asset: bool
    has_livestock_asset: bool
    has_property_asset: bool
    has_high_value_assets: bool
    high_value_asset_count: int
    average_asset_condition: float
    location_stability_score: float
    primary_device_model: Optional[str]
    primary_device_tier_score: int
    unique_devices_count: int
    asset_to_device_ratio: float
    image_span_days: int
    images_per_day: float
    has_recent_images: bool
    asset_concentration_score: float
    average_detection_confidence: float

class SimpleBatchAnalysisResult(BaseModel):
    """Simplified analysis result for create_batch response - focuses only on key results."""
    batch_id: str
    loan_id: str
    analysis_timestamp: datetime
    total_images_processed: int
    total_assets_detected: int
    credit_features: Dict[str, Any]
    detected_assets: List[Dict[str, Any]]
    summary: Dict[str, Any]
    """Simplified model for credit scoring features."""
    total_asset_value: float = 0.0
    asset_categories: Dict[str, int] = {}
    has_high_value_assets: bool = False
    high_value_asset_count: int = 0
    average_asset_condition: float = 0.0
    primary_device_model: Optional[str] = None
    asset_to_device_ratio: float = 0.0
    average_detection_confidence: float = 0.0

class SimplifiedDetectedAsset(BaseModel):
    """Simplified model for a detected asset without redundant fields."""
    asset_type: str
    asset_category: str
    estimated_value: float
    condition_score: float
    detection_confidence: float
    image_source: str
    timestamp: Optional[str] = None

class SimplifiedAnalysisResult(BaseModel):
    """Simplified analysis result without redundant processing data."""
    total_assets_detected: int
    exif_verification_rate: str
    credit_features: Dict[str, Any]
    detected_assets: List[SimplifiedDetectedAsset]
    unique_asset_types: int
    asset_categories_found: List[str]
    has_location_data: bool
    devices_detected: List[str]

class CleanBatchResponse(BaseModel):
    """Clean, minimal batch response without redundancy."""
    batch_id: str
    user_id: str
    status: str
    total_files: int
    completed_at: Optional[datetime] = None
    analysis_result: Optional[SimplifiedAnalysisResult] = None
    location_stability_score: float
    primary_device_model: Optional[str]
    primary_device_tier_score: int
    loan_id: str
    unique_devices_count: int
    asset_to_device_ratio: float
    image_span_days: int
    images_per_day: float
    has_recent_images: bool
    asset_concentration_score: float
    average_detection_confidence: float

class SimpleBatchAnalysisResult(BaseModel):
    """Simplified analysis result for create_batch response - focuses only on key results."""
    batch_id: str
    loan_id: str
    analysis_timestamp: datetime
    total_images_processed: int
    total_assets_detected: int
    credit_features: Dict[str, Any]
    detected_assets: List[Dict[str, Any]]
    summary: Dict[str, Any]

class AnalysisResult(BaseModel):
    """Model for complete analysis result."""
    result_id: int
    batch_id: str
    user_id: str
    analysis_timestamp: datetime
    images_with_exif: int
    images_without_exif: int
    total_assets_detected: int
    credit_features: CreditFeatures
    detected_assets: List[DetectedAsset]
    exif_verification_rate: str
    processing_summary: Dict[str, Any]

class BatchDetailsResponse(BaseModel):
    """Response model for detailed batch information."""
    batch_id: str
    user_id: str
    status: str
    total_files: int
    file_names: List[str]
    created_at: datetime
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    analysis_result: Optional[AnalysisResult] = None
    loan_id: str

class UserStatistics(BaseModel):
    """Model for user statistics."""
    user_id: str
    total_batches: int
    total_assets: int
    total_estimated_value: float
    batch_statistics: Dict[str, int]
    asset_categories: Dict[str, int]
    asset_statistics: Dict[str, Any]

class CreateBatchResponse(BaseModel):
    """Response model for batch creation."""
    message: str
    batch_id: str
    user_id: str
    status: str
    total_files: int
    estimated_completion_time: str
    status_check_url: str
    loan_id: str
    analysis_result: Optional[SimpleBatchAnalysisResult] = None
