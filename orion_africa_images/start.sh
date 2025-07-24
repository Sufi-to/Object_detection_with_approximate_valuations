#!/bin/bash

# Startup script for Orion Africa Image Analysis Microservice

set -e

echo "🚀 Starting Orion Africa Image Analysis Microservice"
echo "=================================================="

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if Redis is running
check_redis() {
    redis-cli ping >/dev/null 2>&1
}

# Check dependencies
echo "📋 Checking dependencies..."

if ! command_exists python3; then
    echo "❌ Python3 is not installed"
    exit 1
fi

if ! command_exists redis-server; then
    echo "❌ Redis is not installed"
    echo "Please install Redis:"
    echo "  Ubuntu/Debian: sudo apt install redis-server"
    echo "  macOS: brew install redis"
    exit 1
fi

if ! command_exists celery; then
    echo "❌ Celery is not installed"
    echo "Please install requirements: pip install -r requirements.txt"
    exit 1
fi

echo "✅ All dependencies found"

# Start Redis if not running
echo "🔧 Starting Redis..."
if check_redis; then
    echo "✅ Redis is already running"
else
    echo "Starting Redis server..."
    redis-server --daemonize yes
    sleep 2
    if check_redis; then
        echo "✅ Redis started successfully"
    else
        echo "❌ Failed to start Redis"
        exit 1
    fi
fi

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p uploads
mkdir -p test_images
echo "✅ Directories created"

# Function to cleanup on exit
cleanup() {
    echo "🧹 Cleaning up..."
    if [ ! -z "$CELERY_PID" ]; then
        kill $CELERY_PID 2>/dev/null || true
    fi
    if [ ! -z "$API_PID" ]; then
        kill $API_PID 2>/dev/null || true
    fi
}

trap cleanup EXIT

# Start Celery worker in background
echo "🔄 Starting Celery worker..."
celery -A celery_app worker --loglevel=info &
CELERY_PID=$!
sleep 3

# Check if Celery started successfully
if kill -0 $CELERY_PID 2>/dev/null; then
    echo "✅ Celery worker started (PID: $CELERY_PID)"
else
    echo "❌ Failed to start Celery worker"
    exit 1
fi

# Start API server in background
echo "🌐 Starting API server..."
python api.py &
API_PID=$!
sleep 3

# Check if API started successfully
if kill -0 $API_PID 2>/dev/null; then
    echo "✅ API server started (PID: $API_PID)"
else
    echo "❌ Failed to start API server"
    exit 1
fi

echo ""
echo "🎉 Microservice is now running!"
echo "================================"
echo "API URL: http://localhost:8000"
echo "Health Check: http://localhost:8000/health"
echo ""
echo "📝 Next steps:"
echo "1. Add test images to the 'test_images/' directory"
echo "2. Run the test client: python test_client.py"
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for user interrupt
wait
