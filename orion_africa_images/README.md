# Orion Africa Image Analysis Microservice

A microservice for analyzing user images to extract credit scoring insights for healthcare access financing.

## Overview

This microservice processes batches of user-uploaded images to detect assets, extract metadata, and calculate credit scoring features. It's designed to help determine creditworthiness for healthcare financing applications.

## Architecture

- **FastAPI**: REST API for batch image ingestion
- **Celery**: Asynchronous task processing
- **Redis**: Message broker and result backend
- **YOLO**: Object detection for asset identification
- **PIL/ExifRead**: Image metadata extraction

## Features

### Asset Detection
- Vehicle identification (cars, trucks, motorcycles)
- Livestock counting (cattle, sheep, horses)
- Electronics detection (TVs, laptops, phones)
- Furniture and appliance recognition
- Property and building identification

### Credit Scoring Features
- Total asset value calculation
- Asset diversity scoring
- Location stability analysis
- Device-to-asset ratio
- Temporal pattern analysis
- Asset concentration metrics

## Project Structure

```
orion_africa_images/
├── api.py                 # FastAPI application
├── celery_app.py         # Celery configuration
├── config.py             # Business logic and settings
├── image_processor.py    # Image analysis worker
├── report_generator.py   # Report aggregation worker
├── test_client.py        # Testing client
├── requirements.txt      # Python dependencies
├── uploads/              # Temporary file storage
└── test_images/          # Test images directory
```

## Installation

1. **Install Redis**:
   ```bash
   # Ubuntu/Debian
   sudo apt update
   sudo apt install redis-server
   
   # macOS
   brew install redis
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Start Redis server**:
   ```bash
   redis-server
   ```

## Running the Service

1. **Start Celery worker** (in terminal 1):
   ```bash
   celery -A celery_app worker --loglevel=info
   ```

2. **Start the API server** (in terminal 2):
   ```bash
   python api.py
   ```

3. **The API will be available at**: `http://localhost:8000`

## API Endpoints

### Health Check
```
GET /health
```

### Create Analysis Batch
```
POST /analysis/create_batch
Content-Type: multipart/form-data

files: [image1.jpg, image2.png, ...]
```

Response:
```json
{
  "message": "Batch created successfully and processing started",
  "batch_id": "uuid",
  "status": "processing",
  "total_files": 3,
  "estimated_completion_time": "2-5 minutes"
}
```

### Check Batch Status
```
GET /analysis/batch/{batch_id}/status
```

### Get Batch Results
```
GET /analysis/batch/{batch_id}/result
```

## Testing

1. **Add test images**:
   ```bash
   mkdir test_images
   # Add some sample images (car.jpg, house.png, etc.)
   ```

2. **Run the test client**:
   ```bash
   python test_client.py
   ```

## Sample Output

The service generates comprehensive credit scoring reports:

```json
{
  "batch_id": "uuid",
  "analysis_timestamp": "2025-01-24T10:30:00Z",
  "total_images_processed": 3,
  "total_assets_detected": 8,
  "credit_features": {
    "total_asset_value": 25000.00,
    "asset_diversity_score": 5,
    "has_transport_asset": true,
    "has_electronics_asset": true,
    "location_stability_score": 8.5,
    "asset_to_device_ratio": 250.0,
    "average_asset_condition": 7.8
  },
  "summary": {
    "unique_asset_types": 5,
    "asset_categories_found": ["Transport", "Electronics", "Furniture"],
    "devices_detected": ["iPhone 13", "Samsung Galaxy"]
  }
}
```

## Configuration

Modify `config.py` to adjust:
- Asset categories and mappings
- Asset value ranges
- Phone tier scoring
- Detection confidence thresholds

## Production Considerations

1. **Database**: Replace in-memory batch tracking with Redis/PostgreSQL
2. **File Storage**: Use cloud storage (AWS S3, Google Cloud Storage)
3. **Monitoring**: Add logging, metrics, and health checks
4. **Security**: Implement authentication and rate limiting
5. **Scaling**: Use Kubernetes for horizontal scaling

## License

MIT License
