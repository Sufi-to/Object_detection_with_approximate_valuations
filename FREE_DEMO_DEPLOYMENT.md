# 🆓 Free Demo Deployment Options
## Orion Africa Credit Scoring API - Demo Setup

---

## 🎯 Best Free Options for Demo

| Platform | Free Tier | Demo Duration | Effort | Best For |
|----------|-----------|---------------|--------|----------|
| **Render** | ✅ 750 hours/month | Unlimited | Low | **RECOMMENDED** |
| **Railway** | ✅ $5 credit monthly | ~1 month | Low | Great alternative |
| **Fly.io** | ✅ 3 apps free | Unlimited | Medium | Advanced users |
| **Google Cloud Run** | ✅ 2M requests/month | Unlimited | Medium | Google ecosystem |
| **Heroku** | ❌ No longer free | - | - | Discontinued |

---

## 🥇 **RECOMMENDED: Render (100% Free)**

### Why Render for Demo?
- ✅ **Completely free forever** (with limitations)
- ✅ **750 hours/month** - enough for full-time demo
- ✅ **Auto-deploy from GitHub** - push to deploy
- ✅ **Free PostgreSQL** - 90 days retention
- ✅ **Free Redis** - 30 days retention  
- ✅ **Custom domains** - professional URLs
- ✅ **HTTPS included** - SSL certificates automatic

### Limitations (Demo-Friendly)
- Apps sleep after 15 minutes of inactivity (wakes up in ~30 seconds)
- 512MB RAM (sufficient for demo)
- Shared CPU (fine for demo traffic)

### Demo Capacity
- **Concurrent users**: 10-50
- **Requests per day**: 1000+
- **Perfect for**: Investor demos, user testing, proof of concept

---

## 🚀 **Quick Setup: Render Deployment (30 minutes)**

### Step 1: Prepare Repository (10 minutes)

**Create `render.yaml`:**
```yaml
services:
  - type: web
    name: orion-api
    env: python
    buildCommand: "pip install -r orion_africa_images/requirements.txt"
    startCommand: "cd orion_africa_images && python api.py"
    envVars:
      - key: PYTHON_VERSION
        value: 3.12.0
      - key: DATABASE_URL
        fromDatabase:
          name: orion-db
          property: connectionString
      - key: REDIS_URL
        fromService:
          type: redis
          name: orion-redis
          property: connectionString
      - key: PORT
        value: 8000

databases:
  - name: orion-db
    databaseName: orion_credit_scoring
    user: orion_user
    plan: free

services:
  - type: redis
    name: orion-redis
    plan: free
    maxmemoryPolicy: allkeys-lru
```

**Update `orion_africa_images/api.py`:**
```python
# Add at the end of the file
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
```

**Create `build.sh`:**
```bash
#!/bin/bash
echo "Installing dependencies..."
pip install -r orion_africa_images/requirements.txt

echo "Setting up database..."
cd orion_africa_images
python -c "from database import db; print('Database initialized')"
```

### Step 2: Deploy to Render (15 minutes)

1. **Push to GitHub:**
```bash
git add .
git commit -m "Prepare for Render deployment"
git push origin main
```

2. **Create Render Account:**
   - Go to [render.com](https://render.com)
   - Sign up with GitHub account
   - Connect your repository

3. **Deploy:**
   - Click "New +" → "Blueprint"
   - Select your repository
   - Render automatically detects `render.yaml`
   - Click "Apply" to deploy

4. **Access Your Demo:**
   - URL: `https://orion-api.onrender.com`
   - API Docs: `https://orion-api.onrender.com/docs`

### Step 3: Demo-Ready Features (5 minutes)

**Test the deployment:**
```bash
# Health check
curl https://orion-api.onrender.com/health

# User statistics
curl https://orion-api.onrender.com/users/demo_user/statistics
```

---

## 🔷 **Alternative 1: Railway (Free $5 Credit)**

### Setup Railway (20 minutes)

**Install Railway CLI:**
```bash
npm install -g @railway/cli
railway login
```

**Deploy:**
```bash
# In your project directory
railway init
railway add postgresql
railway add redis

# Set environment variables
railway variables set PYTHONPATH=/app/orion_africa_images
railway variables set PORT=8000

# Deploy
railway up
```

**Free tier includes:**
- $5 credit monthly (usually enough for 30 days demo)
- Auto-scaling
- Custom domains
- Monitoring dashboard

---

## 🔶 **Alternative 2: Fly.io (3 Free Apps)**

### Setup Fly.io (30 minutes)

**Install Fly CLI:**
```bash
curl -L https://fly.io/install.sh | sh
fly auth signup
```

**Create `fly.toml`:**
```toml
app = "orion-africa-credit"
primary_region = "jnb"  # Johannesburg for African users

[build]
  builder = "paket/builder:base"
  buildpacks = ["heroku/python"]

[env]
  PORT = "8000"
  PYTHONPATH = "/app/orion_africa_images"

[http_service]
  internal_port = 8000
  force_https = true
  auto_stop_machines = true
  auto_start_machines = true

[[services]]
  internal_port = 8000
  protocol = "tcp"

  [services.concurrency]
    hard_limit = 25
    soft_limit = 20

  [[services.ports]]
    handlers = ["http"]
    port = "80"

  [[services.ports]]
    handlers = ["tls", "http"]
    port = "443"

[[statics]]
  guest_path = "/app/uploads"
  url_prefix = "/uploads"
```

**Deploy:**
```bash
# Create app
fly launch --no-deploy

# Add PostgreSQL
fly postgres create --name orion-db --region jnb

# Add Redis
fly redis create --name orion-redis --region jnb

# Set secrets
fly secrets set DATABASE_URL=your-postgres-url
fly secrets set REDIS_URL=your-redis-url

# Deploy
fly deploy
```

---

## 🔄 **Demo-Specific Modifications**

### 1. Simplified Database Setup (No Migration Needed)

**Update `database.py` for demo:**
```python
import os

class DatabaseManager:
    def __init__(self):
        # Use PostgreSQL if available, SQLite as fallback
        self.database_url = os.getenv('DATABASE_URL')
        if self.database_url:
            # PostgreSQL (production/demo)
            self.use_postgres = True
            self.init_postgres()
        else:
            # SQLite (local development)
            self.use_postgres = False
            self.init_sqlite()
    
    def init_postgres(self):
        """Initialize PostgreSQL for demo deployment."""
        import psycopg2
        from urllib.parse import urlparse
        
        url = urlparse(self.database_url)
        self.conn_params = {
            'host': url.hostname,
            'port': url.port or 5432,
            'database': url.path[1:],
            'user': url.username,
            'password': url.password
        }
        self.init_database()
    
    def init_sqlite(self):
        """Initialize SQLite for local development."""
        self.db_path = os.path.join(os.path.dirname(__file__), "orion_credit_scoring.db")
        self.init_database()
```

### 2. Demo Data Population

**Create `demo_data.py`:**
```python
"""
Populate demo data for testing and demonstrations.
"""
from database import db
import json
from datetime import datetime, timedelta

def populate_demo_data():
    """Add sample data for demo purposes."""
    
    # Create demo users
    demo_users = ["demo_user_1", "demo_user_2", "investor_demo"]
    
    for user_id in demo_users:
        db.create_user(user_id)
        print(f"Created demo user: {user_id}")
    
    # Add sample batch (simulated completed analysis)
    batch_id = "demo-batch-123"
    user_id = "demo_user_1"
    
    # Sample analysis result
    demo_report = {
        "batch_id": batch_id,
        "analysis_timestamp": datetime.utcnow().isoformat(),
        "total_images_processed": 3,
        "images_with_exif_data": 3,
        "images_without_exif_data": 0,
        "total_assets_detected": 5,
        "credit_features": {
            "total_asset_value": 12500.0,
            "asset_diversity_score": 4,
            "has_transport_asset": True,
            "has_electronics_asset": True,
            "location_stability_score": 8.5,
            "primary_device_tier_score": 75,
            "average_detection_confidence": 0.89
        },
        "raw_asset_data": [
            {
                "asset_type": "car",
                "asset_category": "Transport",
                "estimated_value": 8500.0,
                "condition_score": 7.8,
                "detection_confidence": 0.94,
                "device_model": "iPhone 13 Pro",
                "gps_coordinates": {"latitude": -1.2921, "longitude": 36.8219},
                "image_source": "demo_car.jpg"
            },
            {
                "asset_type": "smartphone",
                "asset_category": "Electronics", 
                "estimated_value": 800.0,
                "condition_score": 8.5,
                "detection_confidence": 0.91,
                "device_model": "iPhone 13 Pro",
                "image_source": "demo_phone.jpg"
            }
        ],
        "summary": {
            "exif_verification_rate": "100.0%"
        }
    }
    
    # Save demo data
    db.create_batch(batch_id, user_id, 3, ["demo_car.jpg", "demo_phone.jpg", "demo_house.jpg"], "demo-task-123")
    db.save_analysis_result(batch_id, user_id, demo_report)
    db.update_batch_status(batch_id, 'completed')
    
    print(f"Demo data populated successfully!")
    print(f"Test with: GET /users/{user_id}/statistics")

if __name__ == "__main__":
    populate_demo_data()
```

### 3. Add Demo Endpoint

**Add to `api.py`:**
```python
@app.get("/demo/setup")
async def setup_demo_data():
    """Populate demo data for testing."""
    try:
        from demo_data import populate_demo_data
        populate_demo_data()
        return {
            "message": "Demo data populated successfully",
            "demo_users": ["demo_user_1", "demo_user_2", "investor_demo"],
            "sample_endpoints": {
                "user_stats": "/users/demo_user_1/statistics",
                "batch_details": "/analysis/batch/demo-batch-123/details"
            }
        }
    except Exception as e:
        return {"error": f"Failed to setup demo data: {str(e)}"}

@app.get("/demo/test")
async def demo_test():
    """Quick demo test endpoint."""
    return {
        "message": "🎉 Orion Africa Credit Scoring API Demo",
        "status": "operational",
        "features": [
            "✅ User management",
            "✅ Asset detection",
            "✅ Credit scoring",
            "✅ Database storage",
            "✅ Real-time processing"
        ],
        "next_steps": [
            "Visit /docs for API documentation",
            "Use /demo/setup to populate test data",
            "Try /users/demo_user_1/statistics"
        ]
    }
```

---

## 📊 **Demo Comparison**

### Feature Comparison
| Feature | Render | Railway | Fly.io |
|---------|--------|---------|--------|
| **Cost** | Free forever | $5 credit/month | 3 apps free |
| **Setup Time** | 30 min | 20 min | 30 min |
| **Database** | PostgreSQL ✅ | PostgreSQL ✅ | PostgreSQL ✅ |
| **Custom Domain** | ✅ | ✅ | ✅ |
| **Auto-deploy** | ✅ | ✅ | ✅ |
| **Sleep Mode** | 15 min idle | Usage-based | Yes |
| **African Region** | ❌ | ❌ | ✅ Johannesburg |

### Demo Performance
| Metric | Render | Railway | Fly.io |
|--------|--------|---------|--------|
| **Cold start** | ~30 seconds | ~10 seconds | ~15 seconds |
| **Response time** | 200-500ms | 100-300ms | 150-400ms |
| **Uptime** | 99%+ | 99%+ | 99%+ |
| **Concurrent users** | 10-50 | 20-100 | 15-75 |

---

## 🎯 **My Demo Recommendation**

### **Start with Render** - Here's why:
1. **✅ Truly free** - No credit cards, no time limits
2. **✅ Easy setup** - GitHub integration, auto-deploy
3. **✅ Professional URLs** - Custom domains for investor demos
4. **✅ Reliable** - Good uptime for demos
5. **✅ Full stack** - Database + Redis included

### **Demo Timeline:**
- **Hour 1**: Setup Render account, connect GitHub
- **Hour 2**: Deploy and test basic functionality  
- **Day 1**: Add demo data and polish endpoints
- **Ready for demos**: Professional-grade API online

### **Demo Script Example:**
```bash
# Show health
curl https://your-app.onrender.com/health

# Setup demo data
curl https://your-app.onrender.com/demo/setup

# Show user statistics
curl https://your-app.onrender.com/users/demo_user_1/statistics

# Show batch details
curl https://your-app.onrender.com/analysis/batch/demo-batch-123/details
```

---

## ⚡ **Quick Start Commands**

```bash
# 1. Prepare for deployment
git add .
git commit -m "Prepare demo deployment"
git push origin main

# 2. Go to render.com
# 3. Connect GitHub repository
# 4. Deploy with render.yaml
# 5. Test deployment

# 6. Setup demo data
curl https://your-app.onrender.com/demo/setup

# 7. Your demo is ready! 🎉
```

**Which free option would you like me to help you implement? Render is the easiest and most reliable for demos! 🚀**
