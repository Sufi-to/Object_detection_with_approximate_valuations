"""
FastAPI application for the image analysis microservice.
Provides the batch ingestion API endpoint for credit scoring.
"""
import os
import uuid
import shutil
import asyncio
from contextlib import asynccontextmanager
from typing import List
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Form
from fastapi.responses import JSONResponse
from celery import group, chain
from orion_africa_images.celery_app import celery_app
from orion_africa_images.image_processor import process_image
from orion_africa_images.report_generator import generate_final_report
from orion_africa_images.config import MAX_FILE_SIZE, ALLOWED_EXTENSIONS
from orion_africa_images.database import db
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
    SimplifiedCreditFeatures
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
        print(f"Primary save method failed, using fallback: {e}")
        file.file.seek(0)  # Reset pointer
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    
    # Check actual file size
    if os.path.getsize(file_path) > MAX_FILE_SIZE:
        os.remove(file_path)
        raise HTTPException(status_code=413, detail="File too large")
    
    return os.path.abspath(file_path)

@app.post("/analysis/create_batch", response_model=CreateBatchResponse)
async def create_analysis_batch(
    user_id: str = Form(..., description="Unique identifier for the user"),
    files: List[UploadFile] = File(...)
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
            
            # Debug: Quick EXIF check after upload
            try:
                from PIL import Image
                with Image.open(file_path) as img:
                    exif_data = img.getexif()
                    if exif_data:
                        print(f"✅ EXIF preserved: {file.filename} has {len(exif_data)} EXIF tags after upload")
                    else:
                        print(f"⚠️ EXIF missing: {file.filename} has no EXIF data after upload")
            except Exception as e:
                print(f"🔍 EXIF check error for {file.filename}: {e}")
        
        # Create Celery workflow
        # Step 1: Create a group of image processing tasks (parallel execution)
        image_processing_group = group(
            process_image.s(file_path) for file_path in file_paths
        )
        
        # Step 2: Chain the group to the report generator with user_id (sequential execution)
        workflow = chain(
            image_processing_group,
            generate_final_report.s(batch_id, user_id)
        )
        
        # Execute the workflow
        result = workflow.apply_async()
        
        # Store batch information in database
        db.create_batch(batch_id, user_id, len(files), file_names, result.id)
        
        # Store batch information in memory for quick access
        batch_status[batch_id] = {
            "batch_id": batch_id,
            "user_id": user_id,
            "status": "processing",
            "total_files": len(files),
            "file_names": file_names,
            "task_id": result.id,
            "created_at": "2025-01-24T00:00:00Z"  # In production, use actual timestamp
        }
        
        return CreateBatchResponse(
            message="Batch created successfully and processing started",
            batch_id=batch_id,
            user_id=user_id,
            status="processing",
            total_files=len(files),
            estimated_completion_time="2-5 minutes",
            status_check_url=f"/analysis/batch/{batch_id}/status"
        )
    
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
        if batch_id not in batch_status:
            raise HTTPException(status_code=404, detail="Batch not found")
        
        batch_info = batch_status[batch_id]
        task_id = batch_info["task_id"]
        
        # Get task result with error handling
        try:
            result = celery_app.AsyncResult(task_id)
        except Exception as e:
            print(f"Error getting AsyncResult: {e}")
            return {
                "batch_id": batch_id,
                "status": "error",
                "error": f"Unable to retrieve task status: {str(e)}"
            }
        
        # Check if task is ready with error handling
        try:
            is_ready = result.ready()
        except Exception as e:
            print(f"Error checking if result is ready: {e}")
            return {
                "batch_id": batch_id,
                "status": "error",
                "error": f"Unable to check task status: {str(e)}"
            }
        
        if is_ready:
            # Check if task was successful with error handling
            try:
                is_successful = result.successful()
            except Exception as e:
                print(f"Error checking if result is successful: {e}")
                return {
                    "batch_id": batch_id,
                    "status": "error",
                    "error": f"Unable to determine task success: {str(e)}"
                }
            
            try:
                if is_successful:
                    # Task completed successfully
                    final_report = result.result
                    batch_status[batch_id]["status"] = "completed"
                    batch_status[batch_id]["result"] = final_report
                    
                    return {
                        "batch_id": batch_id,
                        "status": "completed",
                        "progress": 100,
                        "result": final_report
                    }
                else:
                    # Task failed - get exception info carefully
                    error_msg = "Task failed"
                    try:
                        # Check if result.result is accessible
                        if hasattr(result, 'result') and result.result is not None:
                            error_msg = str(result.result)
                        elif hasattr(result, 'traceback') and result.traceback:
                            error_msg = f"Task failed with traceback: {result.traceback}"
                        else:
                            error_msg = f"Task failed with state: {result.state}"
                    except Exception as exc_e:
                        error_msg = f"Task failed (error accessing result): {str(exc_e)}"
                    
                    batch_status[batch_id]["status"] = "failed"
                    batch_status[batch_id]["error"] = error_msg
                    
                    return {
                        "batch_id": batch_id,
                        "status": "failed",
                        "error": error_msg
                    }
            except Exception as e:
                print(f"Error processing task result: {e}")
                return {
                    "batch_id": batch_id,
                    "status": "error",
                    "error": f"Error processing result: {str(e)}"
                }
        else:
            # Task still in progress
            try:
                progress_info = result.info if result.info else {}
            except Exception as e:
                print(f"Error getting task info: {e}")
                progress_info = {}
        
        return {
            "batch_id": batch_id,
            "status": "processing",
            "progress": progress_info.get("progress", 0),
            "current_step": progress_info.get("status", "Starting..."),
            "total_files": batch_info["total_files"]
        }
    except Exception as e:
        print(f"Error in get_batch_status: {e}")
        return {
            "batch_id": batch_id,
            "status": "error",
            "error": f"Unexpected error: {str(e)}"
        }

@app.get("/analysis/batch/{batch_id}/result")
async def get_batch_result(batch_id: str):
    """Get the final result of a completed batch analysis."""
    if batch_id not in batch_status:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    batch_info = batch_status[batch_id]
    
    if batch_info["status"] != "completed":
        raise HTTPException(
            status_code=400, 
            detail=f"Batch is not completed yet. Current status: {batch_info['status']}"
        )
    
    return batch_info.get("result", {})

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
            "completed_at": batch_details.get("completed_at")
        }
        
        # If analysis result exists, create simplified version
        if batch_details.get('analysis_result'):
            result = batch_details['analysis_result']
            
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
            
            # Get core data without duplication
            processing_summary = result.get('processing_summary', {})
            credit_features = result.get('credit_features', {})
            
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
                "asset_categories_found": processing_summary.get("asset_categories_found", []),
                "devices_detected": processing_summary.get("devices_detected", [])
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
