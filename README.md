# Orion Africa Credit Scoring System

AI-powered image analysis for credit risk assessment in African financial institutions. Analyzes uploaded images to extract asset information and generate credit scoring insights using computer vision and EXIF metadata validation.

## Features

- **EXIF Authentication**: Fraud prevention through metadata verification
- **YOLOv8 Object Detection**: Asset identification and valuation
- **User Management**: Complete user activity tracking and portfolio analysis
- **Database Storage**: SQLite with PostgreSQL migration support
- **RESTful API**: FastAPI with interactive documentation
- **Scalable Processing**: Celery workers for background tasks
- **Production Ready**: Multiple deployment options including free platforms

## Architecture

```
FastAPI Server ←→ Redis Broker ←→ Celery Workers
     ↓                              ↓
Database Storage              AI Processing Pipeline
(Users, Batches,             (EXIF → YOLO → Scoring
 Results, Assets)             → Database Storage)
```

## Quick Start

### Local Development
```bash
git clone https://github.com/Sufi-to/orion-africa-credit-scoring.git
cd orion-africa-credit-scoring
./launch.sh
```

### Deploy to Render
[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Sufi-to/orion-africa-credit-scoring)

**One-Click Deployment** or see [RENDER_DEPLOYMENT.md](RENDER_DEPLOYMENT.md) for manual setup.

**Services**: API (http://localhost:8000) | Docs (http://localhost:8000/docs) | Health (http://localhost:8000/health)

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/analysis/create_batch` | POST | Upload images for analysis (requires user_id) |
| `/analysis/batch/{id}/status` | GET | Check processing status |
| `/analysis/batch/{id}/details` | GET | Get detailed results with assets |
| `/users/{id}/batches` | GET | Get all user batches |
| `/users/{id}/statistics` | GET | Get user portfolio statistics |
| `/health` | GET | System health check |

## Usage Example

**Create Analysis Batch:**
```bash
curl -X POST "http://localhost:8000/analysis/create_batch" \
     -F "user_id=user_123" \
     -F "files=@car.jpg" \
     -F "files=@house.jpg"
```

**Response:**
```json
{
  "batch_id": "abc-123-def",
  "user_id": "user_123",
  "status": "processing",
  "total_files": 2,
  "estimated_completion_time": "2-5 minutes"
}
```

**Get Results:**
```bash
curl "http://localhost:8000/analysis/batch/abc-123-def/details"
```

## Input Requirements

**User Data:**
- `user_id`: Unique identifier for the user
- `files`: Image files (JPEG, PNG) containing user assets

**Image Content:** Photos of vehicles, property, electronics, livestock, furniture, or agricultural equipment with intact EXIF metadata for authenticity verification.

## Output Data

**Credit Scoring Features:**
- Asset valuation and diversity metrics
- Location stability analysis
- Device quality assessment
- Authentication verification rates
- Individual asset records with confidence scores

**Sample Output:**
```json
{
  "analysis_result": {
    "credit_features": {
      "total_asset_value": 25000.0,
      "asset_diversity_score": 4,
      "location_stability_score": 8.5,
      "exif_verification_rate": "100.0%"
    },
    "detected_assets": [
      {
        "asset_type": "car",
        "estimated_value": 15000.0,
        "detection_confidence": 0.94,
        "condition_score": 7.8
      }
    ]
  }
}
```

## Credit Scoring Features

The system calculates 15+ financial metrics including:

- **Asset Valuation**: Total estimated value from detected objects
- **Asset Diversity**: Number of unique asset categories
- **Location Stability**: GPS coordinate consistency analysis
- **Device Quality**: Phone tier scoring for income assessment
- **Authentication Rate**: Percentage of images with valid EXIF data
- **Detection Confidence**: AI model confidence scores

**Asset Categories**: Transport, Electronics, Livestock, Property, Furniture, Agriculture

## Database Schema

- **users**: User tracking and activity
- **batches**: Image submission records
- **analysis_results**: Credit scoring features and metrics
- **detected_assets**: Individual asset records with confidence scores

## Project Structure

```
orion-africa-credit-scoring/
├── README.md                    # This documentation
├── launch.sh                    # System launcher
├── requirements.txt             # Dependencies
├── DATABASE_DESIGN.md           # Database documentation
├── DEPLOYMENT_PLAN.md           # Deployment strategies
├── FREE_DEMO_DEPLOYMENT.md      # Free deployment options
└── orion_africa_images/         # Main application
    ├── api.py                   # FastAPI server
    ├── celery_app.py            # Task queue
    ├── image_processor.py       # AI processing
    ├── database.py              # Database operations
    ├── models.py                # Data models
    └── yolov8n.pt              # AI model weights
```

## Security & Compliance

- **Fraud Prevention**: EXIF metadata verification, GPS validation, device authentication
- **Data Protection**: Temporary storage, secure processing, complete audit trails
- **Regulatory Compliance**: GDPR-compatible structure, foreign key constraints, access control

## Development & Testing

**Manual Setup:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
redis-server --daemonize yes
cd orion_africa_images && python api.py
```

**Test with Sample Images:**
```bash
curl -X POST "http://localhost:8000/analysis/create_batch" \
     -F "user_id=test_user" \
     -F "files=@sample_car.jpg"
```

## Troubleshooting

**Redis Issues**: `redis-server --daemonize yes`  
**Port Conflicts**: `lsof -ti:8000 | xargs kill -9`  
**Database Reset**: Delete `orion_africa_images/orion_credit_scoring.db`

## Documentation

- `DATABASE_DESIGN.md`: Complete database schema and relationships
- `DEPLOYMENT_PLAN.md`: Production deployment with cost analysis  
- `FREE_DEMO_DEPLOYMENT.md`: Free cloud deployment for testing
- Interactive API docs available at `/docs` when running

---

**Built for African financial institutions to enable AI-powered credit assessment through secure image analysis.**
