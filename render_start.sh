#!/usr/bin/env bash
# Render start script for Orion Africa Credit Scoring API

set -o errexit  # Exit on error

echo "🚀 Starting Orion Africa Credit Scoring API on Render..."

# Set environment variables
export PYTHONPATH="${PYTHONPATH}:/app/orion_africa_images"

# Change to the application directory
cd orion_africa_images

# Start Redis in background if not already running and if redis-server is available
if [ -z "$REDIS_URL" ]; then
    if command -v redis-server &> /dev/null; then
        echo "🔄 Starting Redis server..."
        redis-server --daemonize yes --port 6379 || echo "⚠️ Could not start Redis, using external Redis if available"
        export REDIS_URL="redis://localhost:6379"
    else
        echo "⚠️ Redis server not available, using external Redis URL if provided"
    fi
fi

# Start Celery worker in background (but don't fail if it can't start)
echo "🔄 Starting Celery worker..."
celery -A celery_app worker --loglevel=info --detach || echo "⚠️ Could not start Celery worker, continuing without background tasks"

# Start the FastAPI application
echo "🚀 Starting FastAPI server..."
python -m uvicorn api:app --host 0.0.0.0 --port ${PORT:-8000}
