#!/bin/bash

# Orion Africa Credit Scoring - Launch Script
# This script sets up and launches the image analysis microservice

set -e

echo "🚀 Launching Orion Africa Credit Scoring System"
echo "================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if Redis is running
check_redis() {
    redis-cli ping >/dev/null 2>&1
}

# Change to script directory
cd "$(dirname "$0")"
PROJECT_DIR="$(pwd)"
CLEANUP_DONE=false

print_info "Project directory: $PROJECT_DIR"

# Check system dependencies
echo ""
print_info "Checking system dependencies..."

if ! command_exists python3; then
    print_error "Python3 is not installed"
    exit 1
fi
print_status "Python3 found"

if ! command_exists redis-server; then
    print_error "Redis is not installed"
    echo "Please install Redis:"
    echo "  Ubuntu/Debian: sudo apt install redis-server"
    echo "  macOS: brew install redis"
    exit 1
fi
print_status "Redis found"

# Check for virtual environment
if [ ! -d "venv" ]; then
    print_info "Creating virtual environment..."
    python3 -m venv venv
    print_status "Virtual environment created"
else
    print_status "Virtual environment exists"
fi

# Activate virtual environment
print_info "Activating virtual environment..."
source venv/bin/activate
print_status "Virtual environment activated"

# Install Python dependencies
print_info "Installing Python dependencies..."
pip install -q --upgrade pip

# Install requirements from microservice directory with proper dependency resolution
pip install -q -r orion_africa_images/requirements.txt
print_status "Dependencies installed"

# Start Redis if not running
print_info "Starting Redis server..."
if check_redis; then
    print_status "Redis is already running"
else
    print_info "Starting Redis server..."
    redis-server --daemonize yes
    sleep 2
    if check_redis; then
        print_status "Redis started successfully"
    else
        print_error "Failed to start Redis"
        exit 1
    fi
fi

# Create necessary directories
print_info "Creating upload directories..."
mkdir -p orion_africa_images/uploads
print_status "Directories created"

# Function to cleanup on exit
cleanup() {
    if [ "$CLEANUP_DONE" = "true" ]; then
        return
    fi
    CLEANUP_DONE=true
    
    echo ""
    print_info "Shutting down services..."
    if [ ! -z "$CELERY_PID" ] && kill -0 $CELERY_PID 2>/dev/null; then
        kill $CELERY_PID 2>/dev/null || true
        print_status "Celery worker stopped"
    fi
    if [ ! -z "$API_PID" ] && kill -0 $API_PID 2>/dev/null; then
        kill $API_PID 2>/dev/null || true
        print_status "API server stopped"
    fi
    echo ""
    print_info "Shutdown complete"
}

trap cleanup EXIT INT TERM

# Start Celery worker
echo ""
print_info "Starting Celery worker..."
# Stay in project root and use full module path
PYTHONPATH=$PROJECT_DIR celery -A orion_africa_images.celery_app worker --loglevel=info --detach
sleep 3

# More robust PID detection
CELERY_PID=$(pgrep -f "celery.*worker" | head -1)
if [ ! -z "$CELERY_PID" ] && kill -0 $CELERY_PID 2>/dev/null; then
    print_status "Celery worker started (PID: $CELERY_PID)"
else
    print_error "Failed to start Celery worker"
    exit 1
fi

# Start API server
print_info "Starting API server..."
cd orion_africa_images
PYTHONPATH=$PROJECT_DIR python api.py &
API_PID=$!
sleep 3

if kill -0 $API_PID 2>/dev/null; then
    print_status "API server started (PID: $API_PID)"
else
    print_error "Failed to start API server"
    exit 1
fi

# Display service information
echo ""
echo "🎉 Orion Africa Credit Scoring System is now running!"
echo "===================================================="
echo ""
echo "📍 Service URLs:"
echo "   API Server: http://localhost:8000"
echo "   API Documentation: http://localhost:8000/docs"
echo "   Health Check: http://localhost:8000/health"
echo ""
echo "📊 Service Status:"
echo "   Redis Server: Running"
echo "   Celery Worker: Running (PID: $CELERY_PID)"
echo "   API Server: Running (PID: $API_PID)"
echo ""
echo "🧪 Quick Test:"
echo "   curl http://localhost:8000/health"
echo ""
echo "📝 Upload Images:"
echo "   POST http://localhost:8000/analysis/create_batch"
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Wait for user interrupt
wait
