#!/bin/bash

# Orion Africa Credit Scoring - Legacy Launch Script
# 
# ⚠️  NOTICE: This script starts both Celery and API in a single process.
# For production use, consider using the separate launch scripts:
#
#   ./launch_celery.sh  - Start only Celery workers
#   ./launch_api.sh     - Start only API server  
#   ./start_services.sh - Service orchestrator (recommended)
#
# This script sets up and launches the image analysis microservice
#
# Virtual Environment Handling:
# - If already in a virtual environment (VIRTUAL_ENV set), uses it
# - If venv, .venv, env, or .env directory exists, activates it
# - Otherwise creates a new 'venv' directory and activates it
#
# Usage:
#   ./launch.sh                    # Use default python3
#   PYTHON_CMD=python3.11 ./launch.sh  # Use specific Python version

set -e

# Allow override of Python executable
PYTHON_CMD="${PYTHON_CMD:-python3}"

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

# Function to check if we're in a virtual environment
in_virtualenv() {
    [ -n "$VIRTUAL_ENV" ] || [ -n "$CONDA_DEFAULT_ENV" ]
}

# Function to find virtual environment directory
find_venv() {
    for venv_name in "venv" ".venv" "env" ".env"; do
        if [ -d "$venv_name" ]; then
            echo "$venv_name"
            return 0
        fi
    done
    return 1
}

# Function to activate virtual environment
activate_venv() {
    local venv_dir="$1"
    if [ -f "$venv_dir/bin/activate" ]; then
        source "$venv_dir/bin/activate"
        return 0
    elif [ -f "$venv_dir/Scripts/activate" ]; then
        # Windows-style virtual environment
        source "$venv_dir/Scripts/activate"
        return 0
    fi
    return 1
}

# Function to check if Redis is running
check_redis() {
    if command_exists redis-cli; then
        redis-cli ping >/dev/null 2>&1
    else
        # Fallback: check if Redis port is open
        nc -z localhost 6379 >/dev/null 2>&1 2>/dev/null || \
        python -c "
import socket
try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
    result = sock.connect_ex(('localhost', 6379))
    sock.close()
    exit(0 if result == 0 else 1)
except:
    exit(1)
" 2>/dev/null
    fi
}

# Change to script directory
cd "$(dirname "$0")"
PROJECT_DIR="$(pwd)"
CLEANUP_DONE=false

print_info "Project directory: $PROJECT_DIR"

# Check system dependencies
echo ""
print_info "Checking system dependencies..."

if ! command_exists "$PYTHON_CMD"; then
    print_error "$PYTHON_CMD is not installed"
    print_info "You can override the Python command with: PYTHON_CMD=python3.11 ./launch.sh"
    exit 1
fi
print_status "$PYTHON_CMD found"

if ! command_exists redis-server; then
    print_error "Redis is not installed"
    echo "Please install Redis:"
    echo "  Ubuntu/Debian: sudo apt install redis-server"
    echo "  macOS: brew install redis"
    exit 1
fi
print_status "Redis found"

# Handle virtual environment
echo ""
print_info "Setting up Python environment..."

if in_virtualenv; then
    print_status "Already in virtual environment: $VIRTUAL_ENV"
else
    # Try to find existing virtual environment
    VENV_DIR=$(find_venv)
    if [ $? -eq 0 ]; then
        print_info "Found virtual environment: $VENV_DIR"
        if activate_venv "$VENV_DIR"; then
            print_status "Virtual environment activated: $VENV_DIR"
        else
            print_error "Failed to activate virtual environment: $VENV_DIR"
            exit 1
        fi
    else
        # Create new virtual environment
        print_info "No virtual environment found, creating one..."
        if $PYTHON_CMD -m venv venv; then
            print_status "Virtual environment created: venv"
            if activate_venv "venv"; then
                print_status "Virtual environment activated: venv"
            else
                print_error "Failed to activate newly created virtual environment"
                exit 1
            fi
        else
            print_error "Failed to create virtual environment"
            exit 1
        fi
    fi
fi

# Verify Python environment
print_info "Python executable: $(which python)"
print_info "Python version: $(python --version 2>&1)"

# Install Python dependencies
print_info "Installing Python dependencies..."
pip install -q --upgrade pip

# Install requirements from microservice directory with proper dependency resolution
if pip install -q -r orion_africa_images/requirements.txt; then
    print_status "Dependencies installed"
else
    print_error "Failed to install dependencies"
    exit 1
fi

# Validate critical imports
print_info "Validating system setup..."
if PYTHONPATH=$PROJECT_DIR python -c "
import sys
try:
    from orion_africa_images.config import YOLO_MODEL_PATH
    from orion_africa_images.database import db
    from orion_africa_images.celery_app import celery_app
    print('✅ All critical modules import successfully')
except ImportError as e:
    print(f'❌ Import error: {e}')
    sys.exit(1)
"; then
    print_status "System validation passed"
else
    print_error "System validation failed"
    exit 1
fi

# Start Redis if not running
print_info "Checking Redis server..."
if check_redis; then
    print_status "Redis is already running"
else
    print_info "Starting Redis server..."
    if command_exists redis-server; then
        redis-server --daemonize yes --port 6379 --bind 127.0.0.1
        sleep 2
        if check_redis; then
            print_status "Redis started successfully"
        else
            print_error "Failed to start Redis"
            print_info "You may need to start Redis manually:"
            print_info "  redis-server --daemonize yes"
            exit 1
        fi
    else
        print_error "Redis server not found"
        exit 1
    fi
fi

# Create necessary directories
print_info "Creating upload directories..."
mkdir -p orion_africa_images/uploads
print_status "Directories created"

# Pre-download YOLO model if not present (this can take time on first run)
print_info "Checking YOLO model..."
if [ ! -f "yolov8n.pt" ] && [ ! -f "orion_africa_images/yolov8n.pt" ]; then
    print_warning "YOLO model not found - will download on first image processing"
    print_info "You can pre-download with: python -c 'from ultralytics import YOLO; YOLO(\"yolov8n.pt\")'"
else
    print_status "YOLO model available"
fi

# Function to cleanup on exit
cleanup() {
    if [ "$CLEANUP_DONE" = "true" ]; then
        return
    fi
    CLEANUP_DONE=true
    
    echo ""
    print_info "Shutting down services..."
    
    # Stop API server
    if [ ! -z "$API_PID" ] && kill -0 $API_PID 2>/dev/null; then
        kill $API_PID 2>/dev/null || true
        sleep 1
        # Force kill if still running
        if kill -0 $API_PID 2>/dev/null; then
            kill -9 $API_PID 2>/dev/null || true
        fi
        print_status "API server stopped"
    fi
    
    # Stop Celery worker
    if [ ! -z "$CELERY_PID" ] && kill -0 $CELERY_PID 2>/dev/null; then
        kill $CELERY_PID 2>/dev/null || true
        sleep 2
        # Force kill if still running
        if kill -0 $CELERY_PID 2>/dev/null; then
            kill -9 $CELERY_PID 2>/dev/null || true
        fi
        print_status "Celery worker stopped"
    fi
    
    # Clean up PID files
    rm -f celery.pid orion_africa_images.pid 2>/dev/null || true
    
    echo ""
    print_info "Shutdown complete"
}

trap cleanup EXIT INT TERM

# Start Celery worker
echo ""
print_info "Starting Celery worker..."
# Stay in project root and use full module path
PYTHONPATH=$PROJECT_DIR celery -A orion_africa_images.celery_app worker --loglevel=info --detach --pidfile=celery.pid
sleep 3

# More robust PID detection - check both pidfile and process list
if [ -f "celery.pid" ]; then
    CELERY_PID=$(cat celery.pid)
elif [ -f "orion_africa_images.pid" ]; then
    CELERY_PID=$(cat orion_africa_images.pid)
else
    CELERY_PID=$(pgrep -f "celery.*orion_africa_images" | head -1)
fi

if [ ! -z "$CELERY_PID" ] && kill -0 $CELERY_PID 2>/dev/null; then
    print_status "Celery worker started (PID: $CELERY_PID)"
else
    print_error "Failed to start Celery worker"
    # Try to get more information about the failure
    print_info "Checking for Celery errors..."
    PYTHONPATH=$PROJECT_DIR celery -A orion_africa_images.celery_app inspect active 2>&1 | head -5
    exit 1
fi

# Start API server
print_info "Starting API server..."
# Stay in project root and use proper module path
PYTHONPATH=$PROJECT_DIR python -m orion_africa_images.api &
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
