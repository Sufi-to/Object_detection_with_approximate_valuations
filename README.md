# 🎯 Orion Africa Credit Scoring System
## AI-Powered Image Analysis for Financial Assessment

An intelligent microservice that analyzes user-uploaded images to extract credit scoring insights for financial institutions in Africa. The system uses computer vision, EXIF metadata validation, and comprehensive database storage to provide reliable asset assessment for credit risk evaluation.

---

## ✨ Key Features

### 🔒 **Authenticity & Security**
- **EXIF-Based Authentication**: Only processes images with verifiable metadata to prevent fraud
- **GPS Verification**: Location consistency analysis for address verification  
- **Device Analysis**: Phone tier scoring for user profiling
- **Complete Audit Trail**: Full traceability for regulatory compliance

### 🤖 **AI-Powered Analysis**
- **YOLOv8 Object Detection**: State-of-the-art asset identification
- **15+ Credit Features**: Comprehensive financial metrics calculation
- **Asset Valuation**: Intelligent estimation of detected assets
- **Condition Assessment**: Asset quality scoring (0-10 scale)

### 🗄️ **Database & User Management**
- **User-Centric Design**: All operations tied to specific users
- **SQLite Database**: Relational storage with PostgreSQL migration path
- **Individual Asset Tracking**: Detailed records with confidence scores
- **Historical Analysis**: Track user asset portfolios over time

### ⚡ **Production Ready**
- **Scalable Architecture**: Celery workers for parallel processing
- **RESTful API**: Standard HTTP endpoints with interactive documentation
- **Real-time Monitoring**: Health checks and processing status
- **Free Deployment Options**: Multiple cloud deployment strategies

---

## 🏗️ System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI API   │    │  Redis Message  │    │ Celery Workers  │
│   (Port 8000)   │◄──►│     Broker      │◄──►│  (Background)   │
│  User Endpoints │    │                 │    │ Image Processing│
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                                              │
         ▼                                              ▼
┌─────────────────┐                            ┌─────────────────┐
│  SQLite/        │                            │ AI Processing   │
│  PostgreSQL     │                            │ Pipeline:       │
│  Database:      │                            │ • EXIF Extract  │
│  • Users        │                            │ • YOLO Detect   │
│  • Batches      │                            │ • Asset Value   │
│  • Results      │                            │ • Credit Score  │
│  • Assets       │                            │ • Store Results │
└─────────────────┘                            └─────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Redis server
- Git

### Installation & Launch

```bash
# 1. Clone repository
git clone https://github.com/Sufi-to/orion-africa-credit-scoring.git
cd orion-africa-credit-scoring

# 2. Launch the complete system (auto-setup)
./launch.sh
```

The launch script automatically:
- ✅ Creates Python virtual environment
- ✅ Installs all dependencies  
- ✅ Starts Redis server
- ✅ Launches Celery workers
- ✅ Starts FastAPI server
- ✅ Initializes database

### 🌐 Service URLs
- **API Server**: http://localhost:8000
- **Interactive Documentation**: http://localhost:8000/docs  
- **Health Check**: http://localhost:8000/health

---

## 📋 API Reference

### 👤 User Management
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/users/{user_id}/batches` | Get all batches for a user |
| `GET` | `/users/{user_id}/statistics` | Get comprehensive user statistics |

### 🔄 Batch Processing  
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/analysis/create_batch` | Upload images for analysis (requires user_id) |
| `GET` | `/analysis/batch/{batch_id}/status` | Check processing status |
| `GET` | `/analysis/batch/{batch_id}/details` | Get detailed batch info with assets |
| `DELETE` | `/analysis/batch/{batch_id}` | Delete batch and cleanup |

### 🔧 System Health
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Comprehensive system health check |
| `GET` | `/docs` | Interactive API documentation |

---

## 💡 Usage Examples

### 1. Create Analysis Batch (Enhanced with User ID)
```bash
curl -X POST "http://localhost:8000/analysis/create_batch" \
     -F "user_id=user_123" \
     -F "files=@car.jpg" \
     -F "files=@house.jpg" \
     -F "files=@livestock.jpg"
```

**Response:**
```json
{
  "message": "Batch created successfully and processing started",
  "batch_id": "abc-123-def",
  "user_id": "user_123", 
  "status": "processing",
  "total_files": 3,
  "estimated_completion_time": "2-5 minutes",
  "status_check_url": "/analysis/batch/abc-123-def/status"
}
```

### 2. Get User Statistics
```bash
curl "http://localhost:8000/users/user_123/statistics"
```

**Response:**
```json
{
  "user_id": "user_123",
  "total_batches": 5,
  "total_assets": 23, 
  "total_estimated_value": 45000.00,
  "batch_statistics": {
    "completed": 4,
    "processing": 1
  },
  "asset_categories": {
    "Transport": 3,
    "Electronics": 8,
    "Livestock": 12
  }
}
```

### 3. Get Detailed Batch Results
```bash
curl "http://localhost:8000/analysis/batch/abc-123-def/details"
```

**Response:**
```json
{
  "batch_id": "abc-123-def",
  "user_id": "user_123",
  "status": "completed",
  "total_files": 3,
  "analysis_result": {
    "credit_features": {
      "total_asset_value": 25000.0,
      "asset_diversity_score": 4,
      "location_stability_score": 8.5,
      "primary_device_tier_score": 75,
      "exif_verification_rate": "100.0%",
      "average_detection_confidence": 0.89
    }
  },
  "detected_assets": [
    {
      "asset_type": "car",
      "estimated_value": 15000.0,
      "detection_confidence": 0.94,
      "condition_score": 7.8,
      "device_model": "iPhone 13 Pro",
      "gps_latitude": -1.2921,
      "gps_longitude": 36.8219,
      "image_source": "car.jpg"
    }
  ]
}
```

---

## 💾 Database Architecture

### 📊 Tables & Relationships

**Users Table**: Track individual users and activity
```sql
CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Batches Table**: Record each image submission
```sql
CREATE TABLE batches (
    batch_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'processing',
    total_files INTEGER NOT NULL,
    file_names TEXT,  -- JSON array
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (user_id)
);
```

**Analysis Results Table**: Store credit scoring features
```sql
CREATE TABLE analysis_results (
    result_id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    total_asset_value REAL,
    asset_diversity_score INTEGER,
    location_stability_score REAL,
    credit_features TEXT,  -- JSON of all 15+ features
    -- ... more fields
);
```

**Detected Assets Table**: Individual asset records
```sql
CREATE TABLE detected_assets (
    asset_id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    asset_type TEXT NOT NULL,
    estimated_value REAL,
    detection_confidence REAL,
    gps_latitude REAL,
    gps_longitude REAL,
    image_source TEXT,
    -- ... more fields
);
```

---

## 🛠️ Project Structure

```
orion-africa-credit-scoring/
├── 📄 README.md                      # This comprehensive documentation
├── 🚀 launch.sh                      # One-command system launcher
├── 📦 requirements.txt               # All Python dependencies
├── 📊 DATABASE_DESIGN.md             # Complete database documentation
├── 🌐 DEPLOYMENT_PLAN.md             # Production deployment strategies  
├── 🆓 FREE_DEMO_DEPLOYMENT.md        # Free demo deployment options
├── 📈 ENHANCEMENT_SUMMARY.md         # Summary of all enhancements
└── 📁 orion_africa_images/           # Main application directory
    ├── 🌐 api.py                     # FastAPI server with user endpoints
    ├── ⚙️  celery_app.py              # Celery task queue configuration
    ├── 📋 config.py                  # Business logic & asset mappings
    ├── 🤖 image_processor.py         # AI image analysis worker
    ├── 📊 report_generator.py        # Credit scoring & report generation
    ├── 💾 database.py                # Database operations & models
    ├── 📋 models.py                  # Pydantic request/response models
    ├── 📝 log_utils.py               # Enhanced logging system
    ├── 🤖 yolov8n.pt                # YOLO model weights
    └── 📁 uploads/                   # Temporary image storage
```

---

## 🎯 Credit Scoring Features

### 📈 15+ Calculated Metrics

| Feature | Description | Credit Impact |
|---------|-------------|---------------|
| **Total Asset Value** | Sum of all detected assets | Primary indicator |
| **Asset Diversity Score** | Number of unique asset types | Risk distribution |
| **Location Stability** | GPS coordinate consistency | Address verification |
| **Device Tier Score** | Phone quality assessment | Income indicator |
| **EXIF Verification Rate** | Image authenticity percentage | Fraud prevention |
| **High-Value Assets** | Assets worth >$1000 | Collateral assessment |
| **Transport Assets** | Vehicle ownership indicator | Mobility & income |
| **Electronics Assets** | Technology access level | Modern lifestyle |
| **Asset Concentration** | Wealth distribution pattern | Risk assessment |
| **Temporal Patterns** | Image timing analysis | Behavioral insights |

### 🏷️ Asset Categories & Valuation

| Category | Examples | Value Range |
|----------|----------|-------------|
| **Transport** | Cars, motorcycles, bicycles | $500 - $50,000 |
| **Livestock** | Cattle, goats, chickens | $50 - $2,000 |
| **Electronics** | TVs, phones, computers | $100 - $3,000 |
| **Property** | Houses, buildings | $5,000 - $200,000 |
| **Furniture** | Sofas, tables, beds | $50 - $2,000 |
| **Agriculture** | Tractors, tools | $500 - $15,000 |

---

## 🌍 Deployment Options

### 🆓 **Free Demo Options** (Perfect for Testing)
- **Render**: Completely free, 750 hours/month
- **Railway**: $5 credit monthly  
- **Fly.io**: 3 free apps with Johannesburg region

### 💰 **Production Options**
- **DigitalOcean**: $50/month (African data centers)
- **AWS**: $100+/month (enterprise scale)
- **VPS**: $20/month (custom control)

### ⚡ **Quick Deploy** 
```bash
# For free demo on Render
git push origin main  # Auto-deploys from GitHub
# Your API: https://your-app.onrender.com
```

*See `FREE_DEMO_DEPLOYMENT.md` for detailed deployment guides.*

---

## 🔒 Security & Compliance

### 🛡️ **Fraud Prevention**
- **EXIF Verification**: Only authentic images processed
- **Location Consistency**: GPS coordinate analysis
- **Device Validation**: Camera model verification
- **Timestamp Verification**: Photo creation time checks

### 📋 **Regulatory Compliance**
- **Complete Audit Trail**: Every operation logged
- **User Data Protection**: GDPR-compatible structure
- **Foreign Key Constraints**: Data integrity guaranteed
- **Access Control**: User-scoped data access

### 🔐 **Production Security**
- HTTPS/SSL certificates (auto-handled by platforms)
- Environment variables for secrets
- Input validation and sanitization
- Rate limiting capabilities
- File upload restrictions

---

## 📊 Performance & Monitoring

### ⚡ **System Performance**
- **Processing Speed**: 1-3 seconds per image
- **Concurrent Users**: 10-1000+ (depending on deployment)
- **Batch Processing**: Up to 20 images per batch
- **Database**: Optimized with strategic indexes

### 📈 **Monitoring Features**
```bash
# Health check with detailed metrics
curl http://localhost:8000/health
```

**Response includes**:
- Database connectivity status
- Redis connection health  
- Disk space monitoring
- Processing success rates
- Average response times

---

## 🧪 Testing & Development

### 🔬 **Testing the System**

1. **Setup Demo Data:**
```bash
curl http://localhost:8000/demo/setup
```

2. **Test with Sample Images:**
```bash
# Create test directory
mkdir test_images
# Add sample images (car.jpg, house.jpg, etc.)

# Test batch upload
curl -X POST "http://localhost:8000/analysis/create_batch" \
     -F "user_id=test_user" \
     -F "files=@test_images/car.jpg" \
     -F "files=@test_images/house.jpg"
```

### 🔧 **Development Setup**

```bash
# Manual development setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Start services manually
redis-server --daemonize yes
cd orion_africa_images
celery -A celery_app worker --loglevel=info &
python api.py
```

---

## 🆘 Troubleshooting

### Common Issues & Solutions

**❌ Redis Connection Failed**
```bash
# Check Redis status
redis-cli ping  # Should return PONG

# Start Redis
redis-server --daemonize yes
```

**❌ Celery Worker Not Starting**
```bash
# Check Python path
cd orion_africa_images
PYTHONPATH=$(pwd) celery -A celery_app worker --loglevel=info
```

**❌ Port 8000 Already in Use**
```bash
# Find and stop process
lsof -ti:8000 | xargs kill -9
```

**❌ Database Issues**
```bash
# Check database file
ls -la orion_africa_images/orion_credit_scoring.db

# Reinitialize database
cd orion_africa_images
python -c "from database import db; print('Database reinitialized')"
```

---

## 🚀 What's New

### Latest Enhancements (v2.0)

#### ✅ **User Management System**
- User-centric API design with user_id requirements
- Complete user activity tracking
- User-specific batch and statistics endpoints

#### ✅ **Comprehensive Database Storage**  
- SQLite database with PostgreSQL migration path
- Individual asset tracking with confidence scores
- Complete audit trail for regulatory compliance
- Performance-optimized with strategic indexing

#### ✅ **Enhanced Credit Scoring**
- 15+ sophisticated financial metrics
- Location stability analysis via GPS
- Device tier scoring for income assessment
- Temporal pattern analysis for behavior insights

#### ✅ **Production-Ready Deployment**
- Multiple cloud deployment strategies
- Free demo options for quick testing
- Comprehensive monitoring and health checks
- Security best practices implementation

---

## 📚 Documentation

- **`DATABASE_DESIGN.md`**: Complete database architecture and SQL examples
- **`DEPLOYMENT_PLAN.md`**: Production deployment strategies and costs
- **`FREE_DEMO_DEPLOYMENT.md`**: Free cloud deployment for demos
- **`ENHANCEMENT_SUMMARY.md`**: Summary of all system improvements

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Make changes and test thoroughly
4. Commit changes: `git commit -m 'Add amazing feature'`
5. Push to branch: `git push origin feature/amazing-feature`
6. Submit a pull request

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 📞 Support

For support and questions:
- 🐛 **Issues**: Create an issue on GitHub
- 📖 **Documentation**: Visit http://localhost:8000/docs when running
- 🔍 **Health Check**: http://localhost:8000/health for system status
- 📧 **Contact**: Reach out to the development team

---

**🌍 Built for financial institutions in Africa to enable better credit assessment through AI-powered image analysis and comprehensive user management.** 

*Transform asset photos into credit insights with confidence, security, and scale.*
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
