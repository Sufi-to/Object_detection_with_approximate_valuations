# Dockerfile for Orion Africa Credit Scoring API
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install system dependencies including OpenCV requirements
RUN apt-get update && apt-get install -y \
    redis-server \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libgcc-s1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY orion_africa_images/ ./orion_africa_images/
COPY render_start.sh .

# Create uploads directory
RUN mkdir -p orion_africa_images/uploads

# Make scripts executable
RUN chmod +x render_start.sh

# Expose port
EXPOSE 8000

# Set environment variables
ENV PYTHONPATH=/app/orion_africa_images
ENV HOST=0.0.0.0
ENV PORT=8000

# Start command
CMD ["./render_start.sh"]
