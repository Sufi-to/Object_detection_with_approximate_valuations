#!/bin/bash

# Orion Africa Credit Scoring Restore Script
# This script restores backups of the PostgreSQL database and uploads directory

set -e

# Configuration
BACKUP_DIR="./backups"

echo "Orion Africa Credit Scoring - Restore Script"
echo "============================================="

# Function to list available backups
list_db_backups() {
    echo "Available PostgreSQL backups:"
    ls -la "$BACKUP_DIR/postgres"/*.sql.gz 2>/dev/null || echo "No PostgreSQL backups found"
}

list_uploads_backups() {
    echo "Available uploads backups:"
    ls -la "$BACKUP_DIR/uploads"/*.tar.gz 2>/dev/null || echo "No uploads backups found"
}

# Check if backup directory exists
if [ ! -d "$BACKUP_DIR" ]; then
    echo "Error: Backup directory $BACKUP_DIR does not exist"
    exit 1
fi

# Show usage if no arguments
if [ $# -eq 0 ]; then
    echo "Usage: $0 [database|uploads|all] [backup_file]"
    echo ""
    echo "Examples:"
    echo "  $0 database orion_db_backup_20250905_120000.sql.gz"
    echo "  $0 uploads uploads_backup_20250905_120000.tar.gz"
    echo "  $0 all  # Restore latest backups"
    echo ""
    list_db_backups
    echo ""
    list_uploads_backups
    exit 1
fi

RESTORE_TYPE=$1
BACKUP_FILE=$2

case $RESTORE_TYPE in
    "database")
        if [ -z "$BACKUP_FILE" ]; then
            echo "Error: Please specify a database backup file"
            list_db_backups
            exit 1
        fi
        
        BACKUP_PATH="$BACKUP_DIR/postgres/$BACKUP_FILE"
        if [ ! -f "$BACKUP_PATH" ]; then
            echo "Error: Backup file $BACKUP_PATH not found"
            exit 1
        fi
        
        echo "Restoring PostgreSQL database from $BACKUP_FILE..."
        echo "WARNING: This will overwrite the current database!"
        read -p "Are you sure? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            # Stop the application
            echo "Stopping application containers..."
            docker-compose stop web worker flower
            
            # Restore database
            echo "Restoring database..."
            gunzip -c "$BACKUP_PATH" | docker exec -i orion-postgres psql -U orion_user -d orion_credit_scoring
            
            # Restart application
            echo "Starting application containers..."
            docker-compose start web worker flower
            
            echo "Database restore completed!"
        else
            echo "Database restore cancelled"
        fi
        ;;
        
    "uploads")
        if [ -z "$BACKUP_FILE" ]; then
            echo "Error: Please specify an uploads backup file"
            list_uploads_backups
            exit 1
        fi
        
        BACKUP_PATH="$BACKUP_DIR/uploads/$BACKUP_FILE"
        if [ ! -f "$BACKUP_PATH" ]; then
            echo "Error: Backup file $BACKUP_PATH not found"
            exit 1
        fi
        
        echo "Restoring uploads from $BACKUP_FILE..."
        echo "WARNING: This will overwrite current uploads!"
        read -p "Are you sure? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            # Backup current uploads
            if [ -d "./uploads" ]; then
                echo "Backing up current uploads..."
                mv ./uploads ./uploads.backup.$(date +%s)
            fi
            
            # Restore uploads
            echo "Restoring uploads..."
            tar -xzf "$BACKUP_PATH" -C .
            
            echo "Uploads restore completed!"
        else
            echo "Uploads restore cancelled"
        fi
        ;;
        
    "all")
        echo "Restoring latest backups..."
        
        # Find latest backups
        LATEST_DB=$(ls -t "$BACKUP_DIR/postgres"/*.sql.gz 2>/dev/null | head -1)
        LATEST_UPLOADS=$(ls -t "$BACKUP_DIR/uploads"/*.tar.gz 2>/dev/null | head -1)
        
        if [ -n "$LATEST_DB" ]; then
            echo "Latest database backup: $(basename "$LATEST_DB")"
        fi
        
        if [ -n "$LATEST_UPLOADS" ]; then
            echo "Latest uploads backup: $(basename "$LATEST_UPLOADS")"
        fi
        
        echo "WARNING: This will overwrite current data!"
        read -p "Are you sure? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            if [ -n "$LATEST_DB" ]; then
                $0 database "$(basename "$LATEST_DB")"
            fi
            
            if [ -n "$LATEST_UPLOADS" ]; then
                $0 uploads "$(basename "$LATEST_UPLOADS")"
            fi
        else
            echo "Restore cancelled"
        fi
        ;;
        
    *)
        echo "Error: Unknown restore type '$RESTORE_TYPE'"
        echo "Use: database, uploads, or all"
        exit 1
        ;;
esac
