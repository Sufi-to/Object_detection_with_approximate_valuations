#!/usr/bin/env bash
# Render start script for Orion Africa Credit Scoring API

set -o errexit  # Exit on error

echo "🚀 Starting Orion Africa Credit Scoring API on Render..."

# Set environment variables
export PYTHONPATH="${PYTHONPATH}:/opt/render/project/src/orion_africa_images"

# Change to the application directory
cd orion_africa_images

# Start Redis in background (for development - in production use Render Redis addon)
if [ -z "$REDIS_URL" ]; then
    echo "🔄 Starting Redis server..."
    redis-server --daemonize yes --port 6379
    export REDIS_URL="redis://localhost:6379"
fi

# Start Celery worker in background
echo "🔄 Starting Celery worker..."
celery -A celery_app worker --loglevel=info --detach

# Start the FastAPI application
echo "🚀 Starting FastAPI server..."
python -m uvicorn api:app --host 0.0.0.0 --port ${PORT:-8000}
