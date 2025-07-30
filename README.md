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

```bash
git clone https://github.com/Sufi-to/orion-africa-credit-scoring.git
cd orion-africa-credit-scoring
./launch.sh
```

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

## Deployment Options

### Free Platforms (Demo/Testing)
- **Render**: Free tier with 750 hours/month
- **Railway**: $5 monthly credit
- **Fly.io**: 3 free apps

### Production Platforms
- **DigitalOcean**: $50/month (African data centers)
- **AWS**: $100+/month (enterprise scale)

See `DEPLOYMENT_PLAN.md` and `FREE_DEMO_DEPLOYMENT.md` for detailed setup instructions.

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
```
orion-africa-credit-scoring/
├── launch.sh                 # Main launch script
├── README.md                 # This file
└── orion_africa_images/      # Main application
    ├── api.py                # FastAPI server
    ├── celery_app.py         # Celery configuration
    ├── config.py             # Business logic & settings
    ├── image_processor.py    # Core image processing
    ├── log_utils.py          # Enhanced logging system
    ├── report_generator.py   # Final report generation
    ├── requirements.txt      # Python dependencies
    ├── yolov8n.pt           # YOLO model weights
    └── uploads/             # Temporary image storage
```

### Configuration

Key settings in `config.py`:
- Asset category mappings
- Mock valuation logic
- YOLO confidence thresholds
- Redis connection settings

### Extending the System

1. **Add New Asset Types**: Update `ASSET_CATEGORIES` in `config.py`
2. **Custom Valuation Logic**: Modify functions in `config.py`
3. **Enhanced Detection**: Upgrade YOLO model or add custom models
4. **Additional Endpoints**: Extend `api.py` with new routes

## 📈 Performance

- **Processing Speed**: ~1-3 seconds per image
- **Concurrent Processing**: Configurable worker count
- **Scalability**: Horizontal scaling with additional Celery workers
- **Memory Efficient**: Optimized for production environments

## 🔧 Troubleshooting

### Common Issues

**Redis Connection Failed**
```bash
# Check if Redis is running
redis-cli ping

# Start Redis manually
redis-server --daemonize yes
```

**Celery Worker Not Starting**
```bash
# Check logs in terminal
# Ensure PYTHONPATH is set correctly
cd orion_africa_images
PYTHONPATH=$(pwd) celery -A celery_app worker --loglevel=info
```

**API Server Not Responding**
```bash
# Check if port 8000 is available
lsof -i :8000

# Test with direct Python
cd orion_africa_images
python api.py
```

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📞 Support

For support and questions:
- Create an issue in the repository
- Check the API documentation at http://localhost:8000/docs
- Review the health check endpoint for service status

---

**Built for financial institutions in Africa to enable better credit assessment through AI-powered image analysis.** - Image Analysis Microservice

This repository contains a microservice that analyzes images from users to extract asset information for credit scoring in healthcare access applications. The service uses AI-powered object detection to identify assets in images and generates comprehensive reports for credit worthiness assessment.

## Overview

This microservice is part of a larger credit scoring engine designed to help users access healthcare services. The image analysis component identifies and evaluates physical assets from user-submitted photos, contributing to an overall credit score calculation.

## Architecture

The system is built using a microservices architecture with the following key components:

### Core Components

1. **API Layer** (`api.py`): FastAPI-based REST API that accepts batch image uploads
2. **Image Processor** (`image_processor.py`): Celery worker that analyzes individual images using YOLO object detection
3. **Report Generator** (`report_generator.py`): Celery worker that aggregates results and generates final reports
4. **Task Queue**: Redis-based message broker for background task processing
5. **Configuration** (`config.py`): Centralized business logic and asset categorization

### Workflow

1. **Image Upload**: Mobile app sends batch of images to `/analysis/create_batch` endpoint
2. **Parallel Processing**: Each image is processed concurrently by image processor workers
3. **Asset Detection**: YOLO model identifies objects and extracts metadata (GPS, device info, timestamps)
4. **Report Generation**: Results are aggregated and financial metrics are calculated
5. **JSON Response**: Comprehensive asset report is generated for credit scoring

## Features

### Asset Analysis
- **Object Detection**: Uses Ultralytics YOLO for identifying physical assets
- **Asset Categorization**: Groups detected objects into categories (Transport, Livestock, Electronics, etc.)
- **Condition Assessment**: Provides condition scores for detected assets
- **Value Estimation**: Assigns mock monetary values to assets for testing

### Metadata Extraction
- **GPS Coordinates**: Extracts location data from image EXIF
- **Device Information**: Identifies camera/phone model used
- **Timestamps**: Captures when photos were taken
- **Location Stability**: Analyzes geographic consistency across images

### Financial Metrics
- **Total Asset Value**: Sum of all detected asset values
- **Asset Diversity Score**: Measures variety of asset types
- **Transport Asset Detection**: Identifies vehicles and transportation assets
- **Asset-to-Device Ratio**: Compares asset value to device quality
- **Location Stability Score**: Evaluates geographic consistency

## Project Structure

```
orion-africa-credit-scoring/
├── README.md                          # This documentation
└── orion_africa_images/               # Main microservice directory
    ├── api.py                         # FastAPI REST API endpoints
    ├── celery_app.py                  # Celery configuration and setup
    ├── config.py                      # Business logic and asset configuration
    ├── image_processor.py             # Image analysis worker
    ├── report_generator.py            # Report aggregation worker
    ├── requirements.txt               # Python dependencies
    ├── start.sh                       # Startup script
    ├── test_client.py                 # Test script for API testing
    ├── uploads/                       # Temporary image storage
    └── README.md                      # Microservice-specific documentation
```

## Installation and Setup

### Prerequisites

- Python 3.8 or higher
- Redis server
- Git

### Step-by-Step Installation

1. **Clone the Repository**
   ```bash
   git clone https://github.com/Sufi-to/orion-africa-credit-scoring.git
   cd orion-africa-credit-scoring
   ```

2. **Create and Activate Virtual Environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Navigate to Microservice Directory**
   ```bash
   cd orion_africa_images
   ```

4. **Install Dependencies**
   ```bash
   pip install --upgrade pip setuptools wheel
   pip install -r requirements.txt
   ```

5. **Install and Start Redis Server**
   
   **On Ubuntu/Debian:**
   ```bash
   sudo apt update
   sudo apt install redis-server
   sudo systemctl start redis-server
   sudo systemctl enable redis-server
   ```
   
   **On macOS:**
   ```bash
   brew install redis
   brew services start redis
   ```
   
   **On Windows:**
   - Download Redis from: https://github.com/microsoftarchive/redis/releases
   - Install and start the Redis service

6. **Verify Redis Installation**
   ```bash
   redis-cli ping
   # Should return: PONG
   ```

## Running the Application

### Option 1: Using the Startup Script (Recommended)

```bash
chmod +x start.sh
./start.sh
```

This script will automatically:
- Start the Celery worker in the background
- Start the FastAPI server
- Display all running processes

### Option 2: Manual Startup

1. **Start Celery Worker** (in first terminal):
   ```bash
   celery -A celery_app worker --loglevel=info
   ```

2. **Start FastAPI Server** (in second terminal):
   ```bash
   python api.py
   ```

The API will be available at: `http://localhost:8000`

## API Documentation

### Endpoints

#### POST `/analysis/create_batch`
Accepts a batch of images for analysis.

**Request:**
- Content-Type: `multipart/form-data`
- Files: Multiple image files (JPEG, PNG, etc.)

**Response:**
```json
{
  "message": "Batch analysis started",
  "batch_id": "unique-batch-identifier",
  "status": "processing"
}
```

#### GET `/health`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-07-24T10:00:00Z"
}
```

### Interactive API Documentation
When the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Testing the Application

### Using the Test Client

1. **Prepare Test Images**
   Create a `test_images` directory and add sample images:
   ```bash
   mkdir test_images
   # Add your test images (car.jpg, house.jpg, livestock.jpg, etc.)
   ```

2. **Run the Test Client**
   ```bash
   python test_client.py
   ```

### Sample Test Images
For comprehensive testing, include images containing:
- **Vehicles**: Cars, motorcycles, bicycles
- **Livestock**: Cows, goats, chickens
- **Electronics**: TVs, refrigerators, computers
- **Property**: Houses, buildings, land
- **Furniture**: Sofas, tables, beds

### Expected Output Format

```json
{
  "batch_id": "batch_20250724_100000",
  "analysis_results": {
    "total_images_processed": 5,
    "total_assets_detected": 12,
    "financial_metrics": {
      "total_asset_value": 25000,
      "asset_diversity_score": 8,
      "has_transport_asset": true,
      "location_stability_score": 0.85,
      "asset_to_device_ratio": 12.5
    },
    "asset_breakdown": {
      "Transport": {
        "count": 2,
        "total_value": 15000,
        "items": ["car", "motorcycle"]
      },
      "Livestock": {
        "count": 5,
        "total_value": 2500,
        "items": ["cow", "goat"]
      }
    },
    "metadata_summary": {
      "unique_locations": 3,
      "date_range": "2025-07-20 to 2025-07-24",
      "device_models": ["iPhone 12", "Samsung Galaxy S21"]
    }
  },
  "processing_time": "45.2 seconds",
  "timestamp": "2025-07-24T10:00:00Z"
}
```

## Configuration

### Asset Categories and Values

The system categorizes detected objects into the following groups:

| Category | Objects | Value Range |
|----------|---------|-------------|
| Transport | car, motorcycle, bicycle, boat | $500 - $15,000 |
| Livestock | cow, horse, sheep, goat, pig | $100 - $1,200 |
| Electronics | tv, laptop, refrigerator, microwave | $100 - $2,000 |
| Furniture | chair, sofa, bed, dining table | $50 - $1,000 |
| Property | house, building | $10,000 - $100,000 |

### Phone Tier Scoring

Device models are scored for the asset-to-device ratio calculation:

| Tier | Score | Examples |
|------|-------|----------|
| Premium | 10 | iPhone 14/15, Samsung Galaxy S23/S24 |
| High-End | 8 | iPhone 12/13, Samsung Galaxy S21/S22 |
| Mid-Range | 6 | iPhone SE, Samsung Galaxy A series |
| Budget | 4 | Basic smartphones |
| Unknown | 5 | Unidentified devices |

## Monitoring and Debugging

### Checking Service Status

1. **API Health Check**
   ```bash
   curl http://localhost:8000/health
   ```

2. **Redis Connection**
   ```bash
   redis-cli ping
   ```

3. **Celery Worker Status**
   ```bash
   celery -A celery_app inspect active
   ```

### Common Issues and Solutions

#### Issue: "Redis connection failed"
**Solution:** 
```bash
sudo systemctl start redis-server
# or
brew services start redis
```

#### Issue: "No module named 'ultralytics'"
**Solution:**
```bash
pip install ultralytics
```

#### Issue: "Permission denied" on start.sh
**Solution:**
```bash
chmod +x start.sh
```

#### Issue: "Port 8000 already in use"
**Solution:**
```bash
# Find and kill the process using port 8000
lsof -ti:8000 | xargs kill -9
```

### Logs and Debugging

- **API Logs**: Displayed in the terminal running the FastAPI server
- **Celery Logs**: Displayed in the terminal running the Celery worker
- **Redis Logs**: Check with `redis-cli monitor`

## Performance Considerations

### Scalability
- **Horizontal Scaling**: Add more Celery workers for increased throughput
- **Image Processing**: YOLO model processing time depends on image size and complexity
- **Memory Usage**: Monitor memory consumption with large image batches

### Optimization Tips
1. **Image Preprocessing**: Resize large images before processing
2. **Batch Size**: Process 5-10 images per batch for optimal performance
3. **Worker Scaling**: Run multiple Celery workers on multi-core systems
4. **Redis Configuration**: Tune Redis memory settings for production

## Production Deployment

### Environment Variables
Create a `.env` file for production configuration:
```env
REDIS_URL=redis://localhost:6379/0
API_HOST=0.0.0.0
API_PORT=8000
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### Docker Deployment
(Optional) For containerized deployment:
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["python", "api.py"]
```

## Security Considerations

1. **File Upload Validation**: Only accept image file types
2. **File Size Limits**: Implement maximum file size restrictions
3. **API Rate Limiting**: Add rate limiting for production use
4. **Input Sanitization**: Validate all user inputs
5. **HTTPS**: Use HTTPS in production environments

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make changes and test thoroughly
4. Commit changes: `git commit -am 'Add feature'`
5. Push to branch: `git push origin feature-name`
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support and Contact

For issues, questions, or contributions:
- Create an issue on GitHub
- Contact the development team
- Review the documentation in `/orion_africa_images/README.md`

## Version History

- **v1.0.0**: Initial release with core image analysis functionality
- Asset detection using YOLO
- Batch processing with Celery
- FastAPI REST endpoints
- Comprehensive financial metrics calculation
