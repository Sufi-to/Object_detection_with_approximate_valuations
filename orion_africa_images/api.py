"""
FastAPI application for the image analysis microservice.
Provides the batch ingestion API endpoint for credit scoring.
"""
import os
import uuid
import shutil
from typing import List
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from celery import group, chain
from celery_app import celery_app
from image_processor import process_image
from report_generator import generate_final_report
from config import MAX_FILE_SIZE, ALLOWED_EXTENSIONS

app = FastAPI(
    title="Orion Africa Image Analysis API",
    description="Microservice for analyzing user images to extract credit scoring insights",
    version="1.0.0"
)

# Store for tracking batch status (in production, use Redis or database)
batch_status = {}

@app.get("/")
async def root():
    """Health check endpoint."""
    return {"message": "Orion Africa Image Analysis API is running", "status": "healthy"}

@app.get("/health")
async def health_check():
    """Detailed health check."""
    try:
        # Test Redis connection
        redis_status = celery_app.control.ping()
        return {
            "status": "healthy",
            "redis_connection": "ok" if redis_status else "error",
            "api_version": "1.0.0"
        }
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )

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
    # Create batch-specific directory
    batch_dir = os.path.join("uploads", batch_id)
    os.makedirs(batch_dir, exist_ok=True)
    
    # Generate unique filename
    file_ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(batch_dir, unique_filename)
    
    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Check actual file size
    if os.path.getsize(file_path) > MAX_FILE_SIZE:
        os.remove(file_path)
        raise HTTPException(status_code=413, detail="File too large")
    
    return os.path.abspath(file_path)

@app.post("/analysis/create_batch")
async def create_analysis_batch(files: List[UploadFile] = File(...)):
    """
    Create a new image analysis batch.
    
    This endpoint accepts multiple image files and processes them asynchronously.
    Returns immediately with a batch ID that can be used to check status.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    if len(files) > 20:  # Limit batch size
        raise HTTPException(status_code=400, detail="Too many files. Maximum 20 files per batch.")
    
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
        # Save all files
        file_paths = []
        for file in files:
            file_path = save_uploaded_file(file, batch_id)
            file_paths.append(file_path)
        
        # Create Celery workflow
        # Step 1: Create a group of image processing tasks (parallel execution)
        image_processing_group = group(
            process_image.s(file_path) for file_path in file_paths
        )
        
        # Step 2: Chain the group to the report generator (sequential execution)
        workflow = chain(
            image_processing_group,
            generate_final_report.s(batch_id)
        )
        
        # Execute the workflow
        result = workflow.apply_async()
        
        # Store batch information
        batch_status[batch_id] = {
            "batch_id": batch_id,
            "status": "processing",
            "total_files": len(files),
            "file_names": [file.filename for file in files],
            "task_id": result.id,
            "created_at": "2025-01-24T00:00:00Z"  # In production, use actual timestamp
        }
        
        return JSONResponse(
            status_code=202,  # HTTP 202 Accepted
            content={
                "message": "Batch created successfully and processing started",
                "batch_id": batch_id,
                "status": "processing",
                "total_files": len(files),
                "estimated_completion_time": "2-5 minutes",
                "status_check_url": f"/analysis/batch/{batch_id}/status"
            }
        )
    
    except Exception as e:
        # Clean up files if something went wrong
        try:
            batch_dir = os.path.join("uploads", batch_id)
            if os.path.exists(batch_dir):
                shutil.rmtree(batch_dir)
        except:
            pass
        
        raise HTTPException(status_code=500, detail=f"Failed to create batch: {str(e)}")

@app.get("/analysis/batch/{batch_id}/status")
async def get_batch_status(batch_id: str):
    """Get the status of a batch analysis."""
    if batch_id not in batch_status:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    batch_info = batch_status[batch_id]
    task_id = batch_info["task_id"]
    
    # Get task result
    result = celery_app.AsyncResult(task_id)
    
    if result.ready():
        if result.successful():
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
            # Task failed
            batch_status[batch_id]["status"] = "failed"
            batch_status[batch_id]["error"] = str(result.result)
            
            return {
                "batch_id": batch_id,
                "status": "failed",
                "error": str(result.result)
            }
    else:
        # Task still in progress
        progress_info = result.info if result.info else {}
        
        return {
            "batch_id": batch_id,
            "status": "processing",
            "progress": progress_info.get("progress", 0),
            "current_step": progress_info.get("status", "Starting..."),
            "total_files": batch_info["total_files"]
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
        batch_dir = os.path.join("uploads", batch_id)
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
