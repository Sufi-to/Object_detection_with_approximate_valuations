# 🗄️ Database Design Documentation
## Orion Africa Credit Scoring System

### Overview
The Orion Africa Credit Scoring system uses a **SQLite relational database** to store user data, batch processing information, and detailed asset analysis results. This document explains the database architecture, design decisions, and usage patterns.

---

## 📊 Database Schema Design

### 1. **Users Table**
```sql
CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
```

**Purpose**: Track individual users of the credit scoring system

**Fields**:
- `user_id`: Unique identifier (phone number, email, or custom ID)
- `created_at`: When the user first registered/used the system
- `last_active`: Track user engagement patterns for analytics

**Usage**:
- User registration and authentication
- Activity tracking for engagement metrics
- User lifecycle management

---

### 2. **Batches Table**
```sql
CREATE TABLE batches (
    batch_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'processing',
    total_files INTEGER NOT NULL,
    file_names TEXT,  -- JSON string of original filenames
    task_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    error_message TEXT,
    FOREIGN KEY (user_id) REFERENCES users (user_id)
)
```

**Purpose**: Track each batch of images submitted for analysis

**Fields**:
- `batch_id`: UUID for each image submission batch
- `user_id`: Links to the user who submitted the images
- `status`: Processing state ('processing', 'completed', 'failed')
- `total_files`: Number of images in the batch
- `file_names`: JSON array of original filenames for audit trail
- `task_id`: Celery task ID for monitoring background processing
- `completed_at`: Timestamp when processing finished
- `error_message`: Error details if processing failed

**Status Flow**:
```
'processing' → 'completed' (success)
             → 'failed' (error)
```

---

### 3. **Analysis Results Table**
```sql
CREATE TABLE analysis_results (
    result_id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    analysis_timestamp TIMESTAMP,
    images_with_exif INTEGER,
    images_without_exif INTEGER,
    total_assets_detected INTEGER,
    total_asset_value REAL,
    asset_diversity_score INTEGER,
    location_stability_score REAL,
    primary_device_model TEXT,
    device_tier_score INTEGER,
    exif_verification_rate TEXT,
    credit_features TEXT,  -- JSON string of all 15+ credit features
    processing_summary TEXT,  -- JSON string of processing metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (batch_id) REFERENCES batches (batch_id),
    FOREIGN KEY (user_id) REFERENCES users (user_id)
)
```

**Purpose**: Store the main credit scoring analysis results

**Key Credit Scoring Fields**:
- `total_asset_value`: Sum of all detected asset values
- `asset_diversity_score`: Number of unique asset types (higher = better)
- `location_stability_score`: GPS coordinate variance (0-10, higher = more stable)
- `primary_device_model`: Most common device used for photos
- `device_tier_score`: Device quality score (higher = better quality phone)
- `exif_verification_rate`: Percentage of images with EXIF data (authenticity)

**JSON Fields**:
- `credit_features`: Complete set of 15+ calculated features including:
  - Asset category breakdowns
  - High-value asset indicators
  - Temporal analysis patterns
  - Device analysis metrics
  - Location stability calculations
- `processing_summary`: Processing metadata and statistics

---

### 4. **Detected Assets Table**
```sql
CREATE TABLE detected_assets (
    asset_id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    result_id INTEGER NOT NULL,
    asset_type TEXT NOT NULL,
    asset_category TEXT NOT NULL,
    estimated_value REAL,
    condition_score REAL,
    detection_confidence REAL,
    device_model TEXT,
    timestamp TEXT,
    gps_latitude REAL,
    gps_longitude REAL,
    image_source TEXT,  -- Which specific image the asset was found in
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (batch_id) REFERENCES batches (batch_id),
    FOREIGN KEY (user_id) REFERENCES users (user_id),
    FOREIGN KEY (result_id) REFERENCES analysis_results (result_id)
)
```

**Purpose**: Store individual detected assets with detailed information

**Asset Information**:
- `asset_type`: Specific object detected (e.g., "car", "smartphone", "cow")
- `asset_category`: Broader category ("Transport", "Electronics", "Livestock", etc.)
- `estimated_value`: Calculated monetary value in USD
- `condition_score`: Asset condition assessment (0-10)

**AI Model Information**:
- `detection_confidence`: How confident the YOLO model is (0.0-1.0)
- Higher confidence = more reliable detection

**Metadata from Image**:
- `device_model`: Camera/phone model from EXIF data
- `timestamp`: When the photo was taken (from EXIF)
- `gps_latitude`, `gps_longitude`: GPS coordinates (if available)
- `image_source`: Original filename for traceability

---

## 🔄 Data Flow Process

### Step 1: User Submission
```
User uploads images with user_id
    ↓
API validates files and user_id
    ↓
Creates batch record in database
    ↓
Starts background processing
```

### Step 2: Background Processing
```
Celery workers process each image:
    ↓
Extract EXIF metadata → Verify authenticity
    ↓
Run YOLO object detection → Identify assets
    ↓
Calculate asset values and conditions
    ↓
Store individual asset records
```

### Step 3: Result Aggregation
```
Report generator combines all asset data:
    ↓
Calculates 15+ credit scoring features
    ↓
Analyzes patterns and trends
    ↓
Saves comprehensive results to database
    ↓
Updates batch status to 'completed'
```

### Step 4: User Queries
```
User queries API endpoints:
    ↓
Database returns structured results
    ↓
API formats as JSON response
    ↓
User receives credit scoring insights
```

---

## 🎯 Key Design Decisions

### 1. **Relational Structure with Foreign Keys**
**Why**: Ensures data integrity and prevents orphaned records
**Benefit**: Can efficiently query user history, asset trends, batch performance

**Example**: Cannot delete a user if they have active batches

### 2. **JSON Storage for Complex Data**
**Why**: Credit features and processing logs are complex nested objects
**Benefit**: Flexibility to store varying feature sets without schema changes

**Example**: Credit features can expand from 15 to 20+ features without database migration

### 3. **Separate Asset Records Table**
**Why**: Each detected asset is stored individually rather than aggregated
**Benefits**:
- Detailed asset-level analysis
- Confidence tracking per asset
- Ability to query specific asset types
- Historical asset trend analysis

### 4. **Comprehensive Audit Trail**
**Why**: Every table has timestamps and links back to users/batches
**Benefits**:
- Complete traceability for regulatory compliance
- Debugging and quality assurance
- Performance monitoring
- User behavior analysis

### 5. **Performance Indexes**
**Indexes Created**:
```sql
CREATE INDEX idx_batches_user_id ON batches (user_id);
CREATE INDEX idx_batches_status ON batches (status);
CREATE INDEX idx_analysis_user_id ON analysis_results (user_id);
CREATE INDEX idx_assets_user_id ON detected_assets (user_id);
CREATE INDEX idx_assets_batch_id ON detected_assets (batch_id);
```

**Why**: Optimizes common query patterns
**Benefit**: Fast user lookups, batch status checks, asset searches

---

## 📈 Credit Scoring Usage Patterns

### User Asset Portfolio Analysis
```sql
-- Get user's total asset value across all batches
SELECT SUM(total_asset_value) as total_portfolio_value
FROM analysis_results 
WHERE user_id = 'user123';

-- Asset diversity trend over time
SELECT asset_diversity_score, created_at 
FROM analysis_results 
WHERE user_id = 'user123' 
ORDER BY created_at;

-- High-confidence, high-value assets only
SELECT asset_type, estimated_value, detection_confidence
FROM detected_assets 
WHERE user_id = 'user123' 
  AND detection_confidence > 0.8 
  AND estimated_value > 1000
ORDER BY estimated_value DESC;
```

### Risk Assessment Queries
```sql
-- EXIF verification rate (authenticity check)
SELECT 
    user_id,
    AVG(images_with_exif * 1.0 / (images_with_exif + images_without_exif)) as auth_rate
FROM analysis_results 
WHERE user_id = 'user123';

-- Location consistency analysis
SELECT 
    COUNT(DISTINCT ROUND(gps_latitude, 3) || ',' || ROUND(gps_longitude, 3)) as unique_locations,
    COUNT(*) as total_assets_with_gps
FROM detected_assets 
WHERE user_id = 'user123' 
  AND gps_latitude IS NOT NULL;

-- Device quality analysis
SELECT 
    primary_device_model, 
    device_tier_score,
    created_at
FROM analysis_results 
WHERE user_id = 'user123'
ORDER BY created_at DESC;
```

### Business Intelligence Queries
```sql
-- Asset category distribution across users
SELECT 
    asset_category,
    COUNT(*) as asset_count,
    AVG(estimated_value) as avg_value,
    SUM(estimated_value) as total_value
FROM detected_assets 
GROUP BY asset_category
ORDER BY total_value DESC;

-- User engagement patterns
SELECT 
    DATE(created_at) as date,
    COUNT(DISTINCT user_id) as active_users,
    COUNT(*) as total_batches
FROM batches 
WHERE created_at >= date('now', '-30 days')
GROUP BY DATE(created_at)
ORDER BY date;

-- Processing success rates
SELECT 
    status,
    COUNT(*) as batch_count,
    COUNT(*) * 100.0 / (SELECT COUNT(*) FROM batches) as percentage
FROM batches 
GROUP BY status;
```

---

## 🔍 Database Operations Examples

### DatabaseManager Class Methods

#### User Management
```python
# Create new user
db.create_user("user123")

# Update user activity
db.update_user_activity("user123")
```

#### Batch Management
```python
# Create new batch
db.create_batch(
    batch_id="batch-uuid", 
    user_id="user123", 
    total_files=5, 
    file_names=["img1.jpg", "img2.jpg"], 
    task_id="celery-task-id"
)

# Update batch status
db.update_batch_status("batch-uuid", "completed")
```

#### Analysis Results
```python
# Save complete analysis
result_id = db.save_analysis_result("batch-uuid", "user123", final_report)

# Get user statistics
stats = db.get_user_statistics("user123")
# Returns: batch counts, asset totals, category breakdowns

# Get batch details with assets
details = db.get_batch_details("batch-uuid", "user123")
# Returns: batch info + analysis results + detected assets
```

---

## 🚀 Scalability Considerations

### Current Design (SQLite)
- **Pros**: Simple, no setup, ACID compliant
- **Limits**: Single-writer, ~1TB max size
- **Good for**: MVP, development, small-medium deployments

### Future Migration Path (PostgreSQL)
```sql
-- Easy migration to PostgreSQL when scaling:
-- 1. Export SQLite data
-- 2. Recreate schema in PostgreSQL
-- 3. Import data
-- 4. Update connection string
-- 5. Add advanced indexes and partitioning
```

### Performance Optimizations
- **Partitioning**: Split detected_assets by date/user_id
- **Archiving**: Move old batches to separate tables
- **Caching**: Redis for frequently accessed user statistics
- **Read Replicas**: For analytics and reporting queries

---

## 🔒 Security and Compliance

### Data Protection
- **User Privacy**: User IDs are opaque identifiers
- **GPS Data**: Stored securely for location stability analysis
- **Audit Trail**: Complete history of all operations

### Regulatory Compliance
- **GDPR**: Users can request data deletion
- **Data Retention**: Configurable retention policies
- **Access Control**: User-scoped data access

### Data Integrity
- **Foreign Keys**: Prevent orphaned records
- **Transactions**: Atomic operations
- **Backups**: Regular SQLite database backups

---

## 📊 Monitoring and Analytics

### Key Metrics to Track
```sql
-- System health metrics
SELECT 
    COUNT(*) as total_users,
    COUNT(CASE WHEN last_active >= date('now', '-7 days') THEN 1 END) as active_users,
    COUNT(CASE WHEN created_at >= date('now', '-1 day') THEN 1 END) as new_users
FROM users;

-- Processing performance
SELECT 
    AVG(julianday(completed_at) - julianday(created_at)) * 24 * 60 as avg_processing_minutes,
    COUNT(CASE WHEN status = 'completed' THEN 1 END) * 100.0 / COUNT(*) as success_rate
FROM batches 
WHERE created_at >= date('now', '-7 days');

-- Asset detection quality
SELECT 
    AVG(detection_confidence) as avg_confidence,
    COUNT(CASE WHEN detection_confidence > 0.8 THEN 1 END) * 100.0 / COUNT(*) as high_confidence_rate
FROM detected_assets
WHERE created_at >= date('now', '-7 days');
```

---

This database design provides a solid foundation for the credit scoring system while maintaining flexibility for future enhancements and scaling requirements.
