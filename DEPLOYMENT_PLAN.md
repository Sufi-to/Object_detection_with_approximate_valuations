# 🚀 Deployment Plan: Orion Africa Credit Scoring API
## From Development to Production

---

## 📋 Executive Summary

This document outlines multiple deployment strategies for taking the Orion Africa Credit Scoring API from local development to a production-ready online service. Each option is analyzed for cost, complexity, scalability, and suitability for different use cases.

---

## 🎯 Deployment Options Overview

| Option | Cost (Monthly) | Complexity | Scalability | Time to Deploy | Best For |
|--------|---------------|------------|-------------|----------------|----------|
| **Railway** | $5-20 | Low | Medium | 1-2 hours | MVP/Demo |
| **DigitalOcean App Platform** | $12-50 | Low-Medium | High | 2-4 hours | Small-Medium Business |
| **AWS ECS/Fargate** | $20-100+ | Medium | Very High | 1-2 days | Enterprise |
| **Google Cloud Run** | $10-50 | Medium | High | 4-8 hours | Modern Containerized |
| **VPS (DigitalOcean Droplet)** | $6-40 | High | Medium | 4-8 hours | Custom Control |

---

## 🥇 **RECOMMENDED: Railway Deployment** (Easiest Start)

### Why Railway?
- **Simplest deployment** - Git push to deploy
- **Built-in database** - PostgreSQL included
- **Automatic HTTPS** - SSL certificates handled
- **Environment management** - Easy config
- **Reasonable pricing** - Great for MVPs

### Cost Breakdown
- **Starter Plan**: $5/month per service
- **Pro Plan**: $20/month (recommended)
- **Database**: Included in plan
- **Total**: ~$20-40/month for full stack

### Implementation Steps

#### Phase 1: Preparation (30 minutes)
```bash
# 1. Install Railway CLI
npm install -g @railway/cli

# 2. Create Railway account
railway login

# 3. Prepare repository
git add .
git commit -m "Prepare for Railway deployment"
```

#### Phase 2: Configuration Files (45 minutes)

**Create `railway.json`:**
```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "NIXPACKS"
  },
  "deploy": {
    "startCommand": "./deploy.sh",
    "healthcheckPath": "/health"
  }
}
```

**Create `deploy.sh`:**
```bash
#!/bin/bash
# Railway deployment script

echo "🚀 Starting Orion Africa Credit Scoring API"

# Install dependencies
pip install -r orion_africa_images/requirements.txt

# Start Redis (Railway provides Redis addon)
redis-server --daemonize yes

# Start Celery worker in background
cd orion_africa_images
PYTHONPATH=$(pwd) celery -A celery_app worker --loglevel=info --detach

# Start API server
python api.py
```

**Create `Procfile`:**
```
web: cd orion_africa_images && python api.py
worker: cd orion_africa_images && PYTHONPATH=$(pwd) celery -A celery_app worker --loglevel=info
```

#### Phase 3: Database Migration (30 minutes)

**Update `database.py` for PostgreSQL:**
```python
import os
import psycopg2
from urllib.parse import urlparse

# Use PostgreSQL in production, SQLite in development
if os.getenv('DATABASE_URL'):
    # Railway PostgreSQL
    DATABASE_URL = os.getenv('DATABASE_URL')
    # PostgreSQL connection code
else:
    # Local SQLite
    DATABASE_PATH = os.path.join(os.path.dirname(__file__), "orion_credit_scoring.db")
```

#### Phase 4: Environment Variables
```bash
# Set in Railway dashboard
REDIS_URL=redis://railway-redis:6379
DATABASE_URL=postgresql://user:pass@host:port/dbname
PYTHONPATH=/app/orion_africa_images
PORT=8000
```

#### Phase 5: Deploy (15 minutes)
```bash
# Initialize Railway project
railway init

# Deploy
railway up

# Add PostgreSQL
railway add postgresql

# Add Redis
railway add redis

# View logs
railway logs
```

### Expected Results
- **URL**: `https://your-app.railway.app`
- **Database**: Managed PostgreSQL
- **Scaling**: Automatic based on traffic
- **Monitoring**: Built-in metrics dashboard

---

## 🔷 **Alternative 1: DigitalOcean App Platform** (Balanced Option)

### Why DigitalOcean?
- **Managed platform** - Less infrastructure management
- **Predictable pricing** - No surprise bills
- **Great documentation** - Easy to follow guides
- **African data centers** - Lower latency for African users

### Cost Breakdown
- **Basic App**: $12/month
- **Pro App**: $25/month (recommended)
- **Database**: $15/month (managed PostgreSQL)
- **Redis**: $15/month (managed Redis)
- **Total**: ~$50-55/month

### Implementation Steps

#### Phase 1: Containerization (2 hours)

**Create `Dockerfile`:**
```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    redis-server \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY orion_africa_images/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Start script
CMD ["./start.sh"]
```

**Create `start.sh`:**
```bash
#!/bin/bash
set -e

echo "Starting Orion Africa Credit Scoring API"

# Start Redis
redis-server --daemonize yes

# Start Celery worker
cd orion_africa_images
PYTHONPATH=$(pwd) celery -A celery_app worker --loglevel=info --detach

# Start API server
exec python api.py
```

#### Phase 2: App Spec Configuration

**Create `.do/app.yaml`:**
```yaml
name: orion-africa-credit-scoring
services:
- name: api
  source_dir: /
  github:
    repo: your-username/orion-africa-credit-scoring
    branch: main
  run_command: ./start.sh
  environment_slug: python
  instance_count: 1
  instance_size_slug: basic-xxs
  http_port: 8000
  envs:
  - key: DATABASE_URL
    scope: RUN_AND_BUILD_TIME
    type: SECRET
  - key: REDIS_URL
    scope: RUN_AND_BUILD_TIME
    type: SECRET

databases:
- name: orion-db
  engine: PG
  version: "13"
  size: basic-xs

- name: orion-redis
  engine: REDIS
  version: "6"
  size: basic-xs
```

#### Phase 3: Deploy
```bash
# Install doctl
snap install doctl

# Authenticate
doctl auth init

# Create app
doctl apps create .do/app.yaml

# Monitor deployment
doctl apps list
```

---

## ☁️ **Alternative 2: AWS ECS/Fargate** (Enterprise Option)

### Why AWS?
- **Maximum scalability** - Handle any traffic volume
- **Global reach** - Deploy in multiple regions
- **Enterprise features** - Advanced monitoring, security
- **Pay-as-you-use** - Cost-effective for variable traffic

### Cost Breakdown (Monthly)
- **ECS Fargate**: $20-100+ (based on usage)
- **RDS PostgreSQL**: $15-50 (based on size)
- **ElastiCache Redis**: $15-40
- **Load Balancer**: $20
- **Total**: ~$70-210/month

### Implementation Overview

#### Phase 1: Infrastructure as Code (4 hours)

**Create `terraform/main.tf`:**
```hcl
provider "aws" {
  region = "af-south-1"  # Cape Town for African users
}

# VPC and networking
resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name = "orion-vpc"
  }
}

# ECS Cluster
resource "aws_ecs_cluster" "main" {
  name = "orion-cluster"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

# RDS PostgreSQL
resource "aws_db_instance" "postgres" {
  identifier = "orion-postgres"
  engine     = "postgres"
  engine_version = "13.7"
  instance_class = "db.t3.micro"
  allocated_storage = 20
  storage_encrypted = true
  
  db_name  = "orion_db"
  username = "orion_user"
  password = var.db_password
  
  skip_final_snapshot = true
  
  tags = {
    Name = "orion-database"
  }
}

# ElastiCache Redis
resource "aws_elasticache_cluster" "redis" {
  cluster_id           = "orion-redis"
  engine               = "redis"
  node_type            = "cache.t3.micro"
  num_cache_nodes      = 1
  parameter_group_name = "default.redis6.x"
  port                 = 6379
}
```

#### Phase 2: Container Registry (1 hour)
```bash
# Create ECR repository
aws ecr create-repository --repository-name orion-africa-credit-scoring

# Build and push Docker image
docker build -t orion-africa-credit-scoring .
docker tag orion-africa-credit-scoring:latest YOUR_ECR_URL:latest
docker push YOUR_ECR_URL:latest
```

#### Phase 3: ECS Service Definition
```json
{
  "family": "orion-task",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "256",
  "memory": "512",
  "executionRoleArn": "arn:aws:iam::ACCOUNT:role/ecsTaskExecutionRole",
  "containerDefinitions": [
    {
      "name": "orion-api",
      "image": "YOUR_ECR_URL:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "DATABASE_URL",
          "value": "postgresql://user:pass@rds-endpoint:5432/orion_db"
        },
        {
          "name": "REDIS_URL",
          "value": "redis://elasticache-endpoint:6379"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/orion-task",
          "awslogs-region": "af-south-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

---

## 🔧 **Production Enhancements Required**

### 1. Database Migration to PostgreSQL (2 hours)

**Update `requirements.txt`:**
```txt
# Add PostgreSQL support
psycopg2-binary==2.9.7
```

**Update `database.py`:**
```python
import os
import psycopg2
import sqlite3
from urllib.parse import urlparse

class DatabaseManager:
    def __init__(self, db_url: str = None):
        self.db_url = db_url or os.getenv('DATABASE_URL')
        if self.db_url:
            # PostgreSQL connection
            self.is_postgres = True
            url = urlparse(self.db_url)
            self.conn_params = {
                'host': url.hostname,
                'port': url.port,
                'database': url.path[1:],
                'user': url.username,
                'password': url.password
            }
        else:
            # SQLite fallback
            self.is_postgres = False
            self.db_path = DATABASE_PATH
        
        self.init_database()
    
    @contextmanager
    def get_connection(self):
        if self.is_postgres:
            conn = psycopg2.connect(**self.conn_params)
        else:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
        
        try:
            yield conn
        finally:
            conn.close()
```

### 2. Environment Configuration (30 minutes)

**Create `config.py` updates:**
```python
import os
from typing import Optional

class Config:
    # Database
    DATABASE_URL: Optional[str] = os.getenv('DATABASE_URL')
    
    # Redis
    REDIS_URL: str = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    
    # API
    API_HOST: str = os.getenv('API_HOST', '0.0.0.0')
    API_PORT: int = int(os.getenv('PORT', '8000'))
    
    # File Storage
    UPLOAD_FOLDER: str = os.getenv('UPLOAD_FOLDER', 'uploads')
    MAX_FILE_SIZE: int = int(os.getenv('MAX_FILE_SIZE', '10485760'))  # 10MB
    
    # Security
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'your-secret-key-here')
    
    # External Services
    AWS_ACCESS_KEY_ID: Optional[str] = os.getenv('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY: Optional[str] = os.getenv('AWS_SECRET_ACCESS_KEY')
    AWS_REGION: str = os.getenv('AWS_REGION', 'af-south-1')
    S3_BUCKET: Optional[str] = os.getenv('S3_BUCKET')

config = Config()
```

### 3. File Storage Enhancement (1 hour)

**Add S3 support for image storage:**
```python
import boto3
from botocore.exceptions import ClientError

class FileStorage:
    def __init__(self):
        self.use_s3 = bool(config.S3_BUCKET)
        if self.use_s3:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=config.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=config.AWS_SECRET_ACCESS_KEY,
                region_name=config.AWS_REGION
            )
    
    def save_file(self, file_content: bytes, filename: str) -> str:
        if self.use_s3:
            try:
                self.s3_client.put_object(
                    Bucket=config.S3_BUCKET,
                    Key=filename,
                    Body=file_content
                )
                return f"s3://{config.S3_BUCKET}/{filename}"
            except ClientError as e:
                raise Exception(f"Failed to upload to S3: {e}")
        else:
            # Local file storage
            local_path = os.path.join(config.UPLOAD_FOLDER, filename)
            with open(local_path, 'wb') as f:
                f.write(file_content)
            return local_path

file_storage = FileStorage()
```

### 4. Monitoring and Logging (1 hour)

**Add structured logging:**
```python
import logging
import structlog
from pythonjsonlogger import jsonlogger

# Configure structured logging
logging.basicConfig(
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
    level=logging.INFO
)

# JSON formatter for production
json_handler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter()
json_handler.setFormatter(formatter)

logger = structlog.get_logger()
```

**Add health checks:**
```python
@app.get("/health")
async def health_check():
    """Comprehensive health check."""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "checks": {}
    }
    
    # Database check
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            health_status["checks"]["database"] = "ok"
    except Exception as e:
        health_status["checks"]["database"] = f"error: {str(e)}"
        health_status["status"] = "unhealthy"
    
    # Redis check
    try:
        redis_status = celery_app.control.ping()
        health_status["checks"]["redis"] = "ok" if redis_status else "error"
    except Exception as e:
        health_status["checks"]["redis"] = f"error: {str(e)}"
        health_status["status"] = "unhealthy"
    
    # Disk space check
    try:
        disk_usage = shutil.disk_usage('/')
        free_gb = disk_usage.free / (1024**3)
        health_status["checks"]["disk_space"] = f"{free_gb:.1f}GB free"
        if free_gb < 1:
            health_status["status"] = "unhealthy"
    except:
        health_status["checks"]["disk_space"] = "unknown"
    
    status_code = 200 if health_status["status"] == "healthy" else 503
    return JSONResponse(status_code=status_code, content=health_status)
```

---

## 📊 Cost Comparison Analysis

### 6-Month Cost Projection

| Option | Month 1-3 | Month 4-6 | Annual | Scaling Capability |
|--------|-----------|-----------|--------|-------------------|
| **Railway** | $60 | $120 | $360 | Good (auto-scale) |
| **DigitalOcean** | $165 | $300 | $900 | Very Good (manual) |
| **AWS** | $210 | $400 | $1,800 | Excellent (infinite) |
| **VPS** | $60 | $120 | $360 | Limited (manual) |

### Traffic Capacity

| Option | Concurrent Users | Requests/Second | Storage Limit |
|--------|------------------|-----------------|---------------|
| **Railway** | 100-500 | 50-100 | 100GB |
| **DigitalOcean** | 500-2000 | 100-500 | 500GB |
| **AWS** | Unlimited | Unlimited | Unlimited |
| **VPS** | 200-1000 | 100-300 | 500GB |

---

## 🎯 **My Recommendation: Phased Approach**

### Phase 1: MVP Launch (Week 1)
**Use Railway** - $20/month
- Deploy quickly to validate market
- Get real user feedback
- Minimal configuration required
- Built-in monitoring

### Phase 2: Growth (Month 2-3)
**Migrate to DigitalOcean** - $50/month
- Better cost control
- African data centers
- More predictable pricing
- Custom domain setup

### Phase 3: Scale (Month 6+)
**Consider AWS** - $100+/month
- Only when you have consistent traffic
- Multiple regions
- Enterprise features
- Advanced monitoring

---

## 🔒 Security Checklist

### Essential Security Measures
- [ ] HTTPS/SSL certificates (auto-handled by platforms)
- [ ] Environment variables for secrets
- [ ] Database connection encryption
- [ ] Input validation and sanitization
- [ ] Rate limiting on API endpoints
- [ ] CORS configuration
- [ ] File upload restrictions
- [ ] Error message sanitization

### Authentication Options
```python
# Option 1: API Key Authentication
@app.middleware("http")
async def api_key_middleware(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        api_key = request.headers.get("X-API-Key")
        if not api_key or not validate_api_key(api_key):
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid API key"}
            )
    response = await call_next(request)
    return response

# Option 2: JWT Token Authentication  
from fastapi_users import FastAPIUsers
from fastapi_users.authentication import JWTAuthentication
```

---

## 📋 Implementation Timeline

### Option 1: Railway (Recommended for Start)
- **Day 1**: Setup Railway account, configure environment
- **Day 2**: Deploy and test basic functionality
- **Day 3**: Custom domain setup and monitoring
- **Total**: 3 days, $20/month

### Option 2: DigitalOcean 
- **Week 1**: Containerization and configuration
- **Week 2**: Database migration and testing
- **Week 3**: Deployment and optimization
- **Total**: 3 weeks, $50/month

### Option 3: AWS
- **Week 1-2**: Infrastructure setup with Terraform
- **Week 3**: Application deployment and configuration
- **Week 4**: Testing, monitoring, and optimization
- **Total**: 4 weeks, $100+/month

---

## 🚀 Next Steps

1. **Choose your deployment option** based on budget and technical requirements
2. **Review the implementation steps** for your chosen platform
3. **Set up monitoring and alerting** for production readiness
4. **Plan for user authentication** and API access control
5. **Consider backup and disaster recovery** strategies

**Which option would you like to proceed with? I can provide detailed implementation guidance for your chosen deployment strategy.**
