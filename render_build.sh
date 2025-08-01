#!/usr/bin/env bash
# Render build script for Orion Africa Credit Scoring API

set -o errexit  # Exit on error

echo "🚀 Starting Render build process..."

# Install system dependencies for OpenCV
echo "📦 Installing system dependencies..."
apt-get update
apt-get install -y libgl1-mesa-glx libglib2.0-0 libsm6 libxext6 libxrender-dev libgomp1

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create necessary directories
echo "📁 Creating upload directories..."
mkdir -p orion_africa_images/uploads

# Download YOLOv8 model if not present
echo "🤖 Setting up YOLOv8 model..."
cd orion_africa_images
if [ ! -f "yolov8n.pt" ]; then
    echo "Downloading YOLOv8n model..."
    python -c "
from ultralytics import YOLO
model = YOLO('yolov8n.pt')
print('✅ YOLOv8n model ready')
"
fi

echo "✅ Build completed successfully!"
