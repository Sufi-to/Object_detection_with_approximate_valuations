#!/bin/bash

# Orion Africa Credit Scoring Backup Script
# This script creates backups of the PostgreSQL database and uploads directory

set -e

# Configuration
BACKUP_DIR="./backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
DB_BACKUP_DIR="$BACKUP_DIR/postgres"
UPLOADS_BACKUP_DIR="$BACKUP_DIR/uploads"
REDIS_BACKUP_DIR="$BACKUP_DIR/redis"

# Create backup directories if they don't exist
mkdir -p "$DB_BACKUP_DIR" "$UPLOADS_BACKUP_DIR" "$REDIS_BACKUP_DIR"

echo "Starting backup process at $(date)"

# 1. PostgreSQL Database Backup
echo "Creating PostgreSQL database backup..."
docker exec orion-postgres pg_dump -U orion_user -d orion_credit_scoring > "$DB_BACKUP_DIR/orion_db_backup_$TIMESTAMP.sql"

# Create a compressed version
gzip "$DB_BACKUP_DIR/orion_db_backup_$TIMESTAMP.sql"

echo "PostgreSQL backup completed: orion_db_backup_$TIMESTAMP.sql.gz"

# 2. Redis Backup (if needed)
echo "Creating Redis backup..."
docker exec orion-africa-credit-scoring-redis-1 redis-cli --rdb "/backups/redis_backup_$TIMESTAMP.rdb" || echo "Redis backup skipped - no data or service not running"

# 3. Uploads Directory Backup
echo "Creating uploads directory backup..."
if [ -d "./uploads" ] && [ "$(ls -A ./uploads)" ]; then
    tar -czf "$UPLOADS_BACKUP_DIR/uploads_backup_$TIMESTAMP.tar.gz" -C . uploads/
    echo "Uploads backup completed: uploads_backup_$TIMESTAMP.tar.gz"
else
    echo "No uploads directory or it's empty - skipping uploads backup"
fi

# 4. Clean up old backups (keep last 7 days)
echo "Cleaning up old backups (keeping last 7 days)..."
find "$DB_BACKUP_DIR" -name "*.sql.gz" -mtime +7 -delete
find "$UPLOADS_BACKUP_DIR" -name "*.tar.gz" -mtime +7 -delete
find "$REDIS_BACKUP_DIR" -name "*.rdb" -mtime +7 -delete

echo "Backup process completed at $(date)"
echo "Backup files saved in: $BACKUP_DIR"
