"""
FastAPI application for the image analysis microservice.
Provides the batch ingestion API endpoint for credit scoring.
"""
import os
import uuid
import shutil
import asyncio
from datetime import datetime
from contextlib import asynccontextmanager
from typing import List, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from celery import group, chain
from orion_africa_images.celery_app import celery_app
from orion_africa_images.image_processor import process_image
from orion_africa_images.report_generator import generate_final_report
from orion_africa_images.external_api_client import send_to_rule_based_api
from orion_africa_images.config import MAX_FILE_SIZE, ALLOWED_EXTENSIONS
from orion_africa_images.database_postgres import db
from orion_africa_images.log_utils import log_info, log_error, log_success
from orion_africa_images.models import (
    CreateBatchResponse, 
    BatchStatusResponse, 
    BatchDetailsResponse,
    UserStatistics,
    DetectedAsset,
    AnalysisResult,
    CleanBatchResponse,
    SimplifiedAnalysisResult,
    SimplifiedDetectedAsset,
    SimpleBatchAnalysisResult
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan to prevent asyncio cancellation errors."""
    # Startup
    print("🚀 Starting Orion Africa Credit Scoring API...")
    try:
        # Initialize any startup tasks here
        print("✅ API initialized successfully")
    except Exception as e:
        print(f"⚠️ Startup warning: {e}")
    
    yield
    
    # Shutdown
    print("🔄 Shutting down API...")
    try:
        # Clean shutdown tasks
        print("✅ API shutdown complete")
    except Exception as e:
        print(f"⚠️ Shutdown warning: {e}")

app = FastAPI(
    title="Orion Africa Image Analysis API",
    description="Microservice for analyzing user images to extract credit scoring insights",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware - must be added before any routes
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=False,  
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store for tracking batch status (in production, use Redis or database)
batch_status = {}

@app.get("/")
async def root():
    """Health check endpoint."""
    return {"message": "Orion Africa Image Analysis API is running", "status": "healthy"}

@app.get("/health")
async def health_check():
    """Detailed health check with graceful Redis handling."""
    health_data = {
        "status": "healthy",
        "api_version": "1.0.0",
        "database": "ok"
    }
    
    # Test Redis connection with timeout and proper error handling
    try:
        # Use a very short timeout to avoid blocking
        redis_status = celery_app.control.ping(timeout=1.0)
        health_data["redis_connection"] = "ok" if redis_status else "error"
    except Exception:
        # Don't let Redis issues affect the main API health
        health_data["redis_connection"] = "error"
        health_data["redis_note"] = "Celery workers may be unavailable"
    
    return health_data

def validate_file(file: UploadFile) -> bool:
    """Validate uploaded file."""
    # Check file extension
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        return False
    
    # Check file size (this is approximate, real size checked during save)
    if hasattr(file, 'size') and file.size > MAX_FILE_SIZE:
        return False
    
    return True

def save_uploaded_file(file: UploadFile, batch_id: str) -> str:
    """Save uploaded file to disk and return file path."""
    # Create batch-specific directory with absolute path
    base_dir = os.path.join(os.path.dirname(__file__), "uploads")
    batch_dir = os.path.join(base_dir, batch_id)
    os.makedirs(batch_dir, exist_ok=True)
    
    # Generate unique filename
    file_ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(batch_dir, unique_filename)
    
        # Save file - use read() to preserve EXIF data
    try:
        # Read the entire file content
        file_content = file.file.read()
        
        # Write to disk in binary mode to preserve metadata
        with open(file_path, "wb") as buffer:
            buffer.write(file_content)
        
        # Reset file pointer for any subsequent operations
        file.file.seek(0)
        
    except Exception as e:
        # Fallback to original method if needed
        file.file.seek(0)  # Reset pointer
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)    # Check actual file size
    if os.path.getsize(file_path) > MAX_FILE_SIZE:
        os.remove(file_path)
        raise HTTPException(status_code=413, detail="File too large")
    
    return os.path.abspath(file_path)



@app.post("/analysis/create_batch", response_model=CreateBatchResponse)
async def create_analysis_batch(
    user_id: str = Form(..., description="Unique identifier for the user"),
    files: List[UploadFile] = File(...),
    loan_id: str = Form(..., description="Required loan identifier")
    # background_tasks: BackgroundTasks
):
    """
    Create a new image analysis batch for a specific user.
    
    This endpoint accepts multiple image files and processes them asynchronously.
    Returns immediately with a batch ID that can be used to check status.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    if len(files) > 20:  # Limit batch size
        raise HTTPException(status_code=400, detail="Too many files. Maximum 20 files per batch.")
    
    if not user_id or not user_id.strip():
        raise HTTPException(status_code=400, detail="User ID is required")
    
    # Validate all files first
    for file in files:
        if not validate_file(file):
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid file: {file.filename}. Must be an image file under {MAX_FILE_SIZE/1024/1024:.1f}MB."
            )
    
    # Generate batch ID
    batch_id = str(uuid.uuid4())
    
    try:
        # Create or update user in database
        db.create_user(user_id)
        db.update_user_activity(user_id)
        
        # Save all files
        file_paths = []
        file_names = []
        for file in files:
            file_path = save_uploaded_file(file, batch_id)
            file_paths.append(file_path)
            file_names.append(file.filename)
        
        # Process images synchronously
        # Step 1: Process all images (parallel execution using Celery)
        image_processing_group = group(
            process_image.s(file_path) for file_path in file_paths
        )
        
        # Execute image processing synchronously
        image_results = image_processing_group.apply()
        
        # Collect results from image processing
        all_asset_records = []
        for result in image_results:
            try:
                asset_records = result.get()  # This will block until result is ready
                all_asset_records.append(asset_records)
            except Exception as e:
                log_error(f"Error processing image in batch {batch_id}: {e}")
                all_asset_records.append([])  # Add empty list for failed processing
        
        # Step 2: Generate final report synchronously
        final_report_task = generate_final_report.s(all_asset_records, batch_id, user_id)
        final_report_result = final_report_task.apply()
        
        # Get the final report
        try:
            analysis_result = final_report_result.get()
            batch_status_value = "completed"
            log_success(f"Batch {batch_id} completed successfully")
            
            # Create simplified analysis result for response (excluding processing logs)
            simplified_result = SimpleBatchAnalysisResult(
                batch_id=batch_id,
                loan_id=loan_id,
                analysis_timestamp=analysis_result.get("analysis_timestamp", datetime.now()),
                total_images_processed=analysis_result.get("total_images_processed", len(files)),
                total_assets_detected=analysis_result.get("total_assets_detected", 0),
                credit_features=analysis_result.get("credit_features", {}),
                detected_assets=analysis_result.get("raw_asset_data", []),
                summary=analysis_result.get("summary", {})
            )
        except Exception as e:
            log_error(f"Error generating final report for batch {batch_id}: {e}")
            analysis_result = None
            simplified_result = None
            batch_status_value = "failed"
        
        # Store batch information in database with final status
        db.create_batch(batch_id, user_id, loan_id, len(files), file_names, None)
        
        # Update batch status after processing
        if batch_status_value == "completed":
            db.update_batch_status(batch_id, "completed", None)
        elif batch_status_value == "failed":
            db.update_batch_status(batch_id, "failed", "Processing failed")
        
        # Store the analysis result in database if successful
        if analysis_result and batch_status_value == "completed":
            db.save_analysis_result(batch_id, user_id, analysis_result, loan_id)
        
        
        res =  CreateBatchResponse(
            message="Batch processed successfully" if batch_status_value == "completed" else "Batch processing failed",
            batch_id=batch_id,
            user_id=user_id,
            status=batch_status_value,
            total_files=len(files),
            estimated_completion_time="Completed",
            status_check_url=f"/analysis/batch/{batch_id}/status",
            loan_id=loan_id,
            analysis_result=simplified_result
        )
        
        # Send data to external rule-based credit scoring API (non-blocking)
        if batch_status_value == "completed" and simplified_result:
            try:
                # Convert response to dict for serialization
                payload_for_external_api = res.dict()
                
                # Trigger async task to send data to external API
                external_api_task = send_to_rule_based_api.delay(payload_for_external_api)
                
                # Add external API task info to response for tracking
                if hasattr(res, 'dict'):
                    res_dict = res.dict()
                    res_dict['external_api_task_id'] = external_api_task.id
                
            except Exception as external_api_error:
                # Don't fail the main request if external API call fails
                log_error(f"Failed to trigger external API call for batch {batch_id}: {external_api_error}")

        return res
    
    except Exception as e:
        # Clean up files if something went wrong
        try:
            batch_dir = os.path.join(os.path.dirname(__file__), "uploads", batch_id)
            if os.path.exists(batch_dir):
                shutil.rmtree(batch_dir)
        except:
            pass
        
        raise HTTPException(status_code=500, detail=f"Failed to create batch: {str(e)}")

@app.get("/analysis/batch/{batch_id}/status")
async def get_batch_status(batch_id: str):
    """Get the status of a batch analysis."""
    try:
        # Check in-memory batch status first
        if batch_id in batch_status:
            batch_info = batch_status[batch_id]
            return BatchStatusResponse(
                batch_id=batch_id,
                user_id=batch_info["user_id"],
                status=batch_info["status"],
                total_files=batch_info["total_files"],
                completed_files=batch_info["total_files"] if batch_info["status"] == "completed" else 0,
                progress_percentage=100.0 if batch_info["status"] == "completed" else 0.0,
                estimated_completion_time="Completed" if batch_info["status"] == "completed" else "N/A",
                loan_id=batch_info.get("loan_id", "")
            )
        
        # If not in memory, check database
        try:
            batch_data = db.get_batch_details(batch_id)
            if batch_data:
                return BatchStatusResponse(
                    batch_id=batch_id,
                    user_id=batch_data["user_id"],
                    status=batch_data["status"],
                    total_files=batch_data["total_files"],
                    completed_files=batch_data["total_files"] if batch_data["status"] == "completed" else 0,
                    progress_percentage=100.0 if batch_data["status"] == "completed" else 0.0,
                    estimated_completion_time="Completed" if batch_data["status"] == "completed" else "N/A",
                    loan_id=batch_data.get("loan_id", "")
                )
            else:
                raise HTTPException(status_code=404, detail="Batch not found")
        except Exception as db_error:
            log_error(f"Database error retrieving batch {batch_id}: {db_error}")
            raise HTTPException(status_code=404, detail="Batch not found")
            
    except Exception as e:
        log_error(f"Error in get_batch_status: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving batch status: {str(e)}")

@app.get("/analysis/batch/{batch_id}/result")
async def get_batch_result(batch_id: str):
    """Get the final result of a completed batch analysis."""
    # Always check database first for clean, consistent data
    try:
        analysis_result = db.get_analysis_result(batch_id)
        if analysis_result:
            return analysis_result
        else:
            raise HTTPException(status_code=404, detail="Batch result not found")
    except Exception as e:
        log_error(f"Error retrieving batch result for {batch_id}: {e}")
        raise HTTPException(status_code=404, detail="Batch not found")

@app.delete("/analysis/batch/{batch_id}")
async def delete_batch(batch_id: str):
    """Delete a batch and clean up associated files."""
    if batch_id not in batch_status:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    try:
        # Cancel the task if it's still running
        batch_info = batch_status[batch_id]
        if batch_info["status"] == "processing":
            task_id = batch_info["task_id"]
            celery_app.control.revoke(task_id, terminate=True)
        
        # Delete files
        batch_dir = os.path.join(os.path.dirname(__file__), "uploads", batch_id)
        if os.path.exists(batch_dir):
            shutil.rmtree(batch_dir)
        
        # Remove from status tracking
        del batch_status[batch_id]
        
        return {"message": "Batch deleted successfully"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete batch: {str(e)}")

@app.get("/analysis/batches")
async def list_batches():
    """List all batches with their current status."""
    return {
        "batches": list(batch_status.values()),
        "total_batches": len(batch_status)
    }

@app.get("/users/{user_id}/batches")
async def get_user_batches(user_id: str, limit: int = 50):
    """Get all batches for a specific user."""
    if limit > 100:
        limit = 100  # Cap the limit
    
    try:
        batches = db.get_user_batches(user_id, limit)
        return {
            "user_id": user_id,
            "batches": batches,
            "total_batches": len(batches)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve user batches: {str(e)}")

@app.get("/users/{user_id}/statistics", response_model=UserStatistics)
async def get_user_statistics(user_id: str):
    """Get comprehensive statistics for a user."""
    try:
        stats = db.get_user_statistics(user_id)
        return UserStatistics(
            user_id=user_id,
            **stats
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve user statistics: {str(e)}")

@app.get("/analysis/batch/{batch_id}/details", response_model=BatchDetailsResponse)
async def get_batch_details(batch_id: str, user_id: str = None):
    """Get detailed information about a specific batch including detected assets."""
    try:
        batch_details = db.get_batch_details(batch_id, user_id)
        if not batch_details:
            raise HTTPException(status_code=404, detail="Batch not found")
        
        # Convert analysis result to proper model format if it exists
        if 'analysis_result' in batch_details and batch_details['analysis_result']:
            result = batch_details['analysis_result']
            
            # Convert detected assets to proper model format if they exist
            if 'detected_assets' in result:
                result['detected_assets'] = [
                    DetectedAsset(**asset) for asset in result['detected_assets']
                ]
            
            # Convert credit features to proper model format
            if 'credit_features' in result and result['credit_features']:
                # Create AnalysisResult object
                batch_details['analysis_result'] = AnalysisResult(**result)
        
        return BatchDetailsResponse(**batch_details)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve batch details: {str(e)}")

@app.get("/analysis/batch/{batch_id}/external_api_status")
async def get_external_api_status(batch_id: str):
    """Get the status of external API call for a batch."""
    try:
        # This would typically be stored in database, but for now we'll provide basic info
        return {
            "batch_id": batch_id,
            "message": "External API calls are processed asynchronously. Check terminal logs for responses."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to check external API status: {str(e)}")

@app.get("/analysis/batch/{batch_id}/clean")
async def get_clean_batch_result(batch_id: str, user_id: str = None):
    """Get a clean, minimal batch result without redundant data."""
    try:
        batch_details = db.get_batch_details(batch_id, user_id)
        if not batch_details:
            raise HTTPException(status_code=404, detail="Batch not found")
        
        clean_response = {
            "batch_id": batch_details["batch_id"],
            "user_id": batch_details["user_id"],
            "status": batch_details["status"],
            "total_files": batch_details["total_files"],
            "completed_at": batch_details.get("completed_at"),
            "loan_id": batch_details.get("loan_id", ""),
            "location_stability_score": 0.0,
            "primary_device_model": None,
            "primary_device_tier_score": 0,
            "unique_devices_count": 0,
            "asset_to_device_ratio": 0.0,
            "image_span_days": 0,
            "images_per_day": 0.0,
            "has_recent_images": False,
            "asset_concentration_score": 0.0,
            "average_detection_confidence": 0.0
        }
        
        # If analysis result exists, create simplified version and populate fields
        if batch_details.get('analysis_result'):
            result = batch_details['analysis_result']
            
            # Get core data from analysis result
            credit_features = result.get('credit_features', {})
            
            # Update response with actual values from analysis
            clean_response.update({
                "location_stability_score": credit_features.get("location_stability_score", 0.0),
                "primary_device_model": credit_features.get("primary_device_model"),
                "primary_device_tier_score": credit_features.get("primary_device_tier_score", 0),
                "unique_devices_count": credit_features.get("unique_devices_count", 0),
                "asset_to_device_ratio": credit_features.get("asset_to_device_ratio", 0.0),
                "image_span_days": credit_features.get("image_span_days", 0),
                "images_per_day": credit_features.get("images_per_day", 0.0),
                "has_recent_images": credit_features.get("has_recent_images", False),
                "asset_concentration_score": credit_features.get("asset_concentration_score", 0.0),
                "average_detection_confidence": credit_features.get("average_detection_confidence", 0.0)
            })
            
            # Create simplified detected assets (remove redundant fields)
            simplified_assets = []
            if 'detected_assets' in result and result['detected_assets']:
                for asset in result['detected_assets']:
                    simplified_assets.append({
                        "asset_type": asset.get("asset_type"),
                        "asset_category": asset.get("asset_category"),
                        "estimated_value": asset.get("estimated_value"),
                        "condition_score": asset.get("condition_score"),
                        "detection_confidence": asset.get("detection_confidence"),
                        "image_source": asset.get("image_source"),
                        "timestamp": asset.get("timestamp")
                    })
            
            # Get processing summary
            processing_summary = result.get('processing_summary', {})
            
            # Create simplified credit features (only key fields)
            simplified_credit_features = {
                "total_asset_value": credit_features.get("total_asset_value", 0.0),
                "asset_categories": credit_features.get("asset_categories", {}),
                "has_high_value_assets": credit_features.get("has_high_value_assets", False),
                "primary_device_model": credit_features.get("primary_device_model"),
                "average_detection_confidence": credit_features.get("average_detection_confidence", 0.0)
            }
            
            clean_response["analysis_result"] = {
                "total_assets_detected": result.get("total_assets_detected", 0),
                "exif_verification_rate": result.get("exif_verification_rate", "0.0%"),
                "credit_features": simplified_credit_features,
                "detected_assets": simplified_assets,
                "unique_asset_types": len(set(asset.get("asset_type") for asset in simplified_assets)),
                "asset_categories_found": list(credit_features.get("asset_categories", {}).keys()),
                "has_location_data": any(asset.get("gps_coordinates") for asset in simplified_assets),
                "devices_detected": [credit_features.get("primary_device_model")] if credit_features.get("primary_device_model") else []
            }
        
        return clean_response
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve clean batch result: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    import signal
    import sys
    import asyncio
    
    def signal_handler(sig, frame):
        print("🔄 Received shutdown signal, cleaning up...")
        sys.exit(0)
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Configure uvicorn with proper settings to avoid lifespan issues
        config = uvicorn.Config(
            app=app,
            host="127.0.0.1",  # Local access only
            port=8000,
            log_level="info",
            access_log=True,
            loop="asyncio"
        )
        server = uvicorn.Server(config)
        
        print("🚀 Starting server...")
        server.run()
        
    except KeyboardInterrupt:
        print("🔄 Server interrupted by user")
    except asyncio.CancelledError:
        print("🔄 Server cancelled gracefully")
    except Exception as e:
        print(f"❌ Server error: {e}")
    finally:
        print("✅ Server shutdown complete")
