# Use Python 3.12 slim image as base
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive
ENV QT_QPA_PLATFORM=offscreen
ENV DISPLAY=:99
ENV DATABASE_PATH=/app/data/orion_credit_scoring.db

# Install system dependencies for OpenCV in headless mode
RUN apt-get update && apt-get install -y \
    # OpenCV dependencies
    libglib2.0-0 \
    libgomp1 \
    libfontconfig1 \
    # OpenGL/Graphics libraries for OpenCV (minimal set)
    libgl1 \
    libglu1-mesa \
    libxext6 \
    libxrender1 \
    # Additional system tools
    curl \
    wget \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Set work directory
WORKDIR /app

# Copy requirements first for better caching
COPY orion_africa_images/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY orion_africa_images/ ./orion_africa_images/
COPY yolov8n.pt ./

# Create non-root user for security first
RUN groupadd --gid 1000 appuser && \
    useradd --create-home --shell /bin/bash --uid 1000 --gid 1000 appuser

# Create directories and set ownership in one step
RUN mkdir -p /app/uploads /app/temp /app/orion_africa_images/uploads /app/data \
    && chown -R appuser:appuser /app \
    && chmod -R 755 /app

# Switch to non-root user
USER appuser

# Verify write permissions
RUN test -w /app/data || (echo "ERROR: /app/data not writable" && exit 1)

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command (can be overridden)
CMD ["uvicorn", "orion_africa_images.api:app", "--host", "0.0.0.0", "--port", "8000"]
