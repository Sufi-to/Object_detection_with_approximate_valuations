# Docker Setup for Orion Africa Credit Scoring

This guide explains how to run the Orion Africa Credit Scoring service using Docker.

## Prerequisites

- Docker Engine 20.10+
- Docker Compose 2.0+
- At least 4GB of available RAM
- At least 2GB of available disk space

## Quick Start

1. **Build and start all services:**
   ```bash
   docker-compose up -d --build
   ```

2. **Run the test script:**
   ```bash
   ./test-docker.sh
   ```

3. **Test the API:**
   ```bash
   python3 test-api.py
   ```

## Services

The Docker setup includes the following services:

### 🌐 Web API (`web`)
- **Port:** 8000
- **URL:** http://localhost:8000
- **Health Check:** http://localhost:8000/health
- **API Docs:** http://localhost:8000/docs

### 👷 Celery Worker (`worker`)
- Processes background image analysis tasks
- Automatically scales based on workload
- Connects to Redis for task queue

### 🔴 Redis (`redis`)
- **Port:** 6379
- Message broker and result backend for Celery
- Data persisted in Docker volume

### 🌺 Flower (`flower`) - Optional
- **Port:** 5555 (when enabled)
- **URL:** http://localhost:5555
- Celery task monitoring dashboard

## Commands

### Development Commands

```bash
# Start all services
docker-compose up -d

# Start with monitoring (includes Flower)
docker-compose --profile monitoring up -d

# View logs
docker-compose logs -f

# View logs for specific service
docker-compose logs -f web
docker-compose logs -f worker

# Stop all services
docker-compose down

# Stop and remove volumes (clears Redis data)
docker-compose down -v

# Rebuild images
docker-compose build --no-cache

# Scale workers
docker-compose up -d --scale worker=3
```

### Debugging Commands

```bash
# Execute commands inside containers
docker-compose exec web bash
docker-compose exec worker bash
docker-compose exec redis redis-cli

# Check service status
docker-compose ps

# View resource usage
docker stats

# Check worker status
docker-compose exec worker celery -A orion_africa_images.celery_app inspect ping
```

## File Structure

```
orion_score/
├── Dockerfile                 # Main application container
├── docker-compose.yml         # Multi-service orchestration
├── .dockerignore             # Files to exclude from build
├── .env                      # Environment variables
├── test-docker.sh            # Docker setup test script
├── test-api.py               # API functionality test
├── orion_africa_images/      # Application code
│   ├── api.py               # FastAPI application
│   ├── celery_app.py        # Celery configuration
│   ├── requirements.txt     # Python dependencies
│   └── ...
└── yolov8n.pt               # YOLO model file
```

## Environment Variables

Key environment variables (defined in `.env`):

- `REDIS_URL`: Redis connection string
- `ENVIRONMENT`: development/production
- `LOG_LEVEL`: Logging level (DEBUG/INFO/WARNING/ERROR)
- `MAX_FILE_SIZE`: Maximum upload file size in bytes

## Health Checks

All services include health checks:

- **Web API**: HTTP GET to `/health`
- **Redis**: Redis ping command
- **Worker**: Celery ping command

## Volumes

- `redis_data`: Persists Redis data
- `./uploads`: Local directory mounted for file uploads
- `./temp`: Local directory for temporary files

## Networking

All services communicate through the `orion-network` Docker network:

- Services can reach each other by service name
- External access through mapped ports only

## Troubleshooting

### Common Issues

1. **Port conflicts:**
   ```bash
   # Check if ports are in use
   netstat -tulpn | grep -E ':(8000|6379|5555)'
   
   # Stop conflicting services
   sudo systemctl stop redis-server
   ```

2. **Memory issues:**
   ```bash
   # Check available memory
   free -h
   
   # Reduce worker concurrency
   # Edit docker-compose.yml: --concurrency=1
   ```

3. **Permission issues:**
   ```bash
   # Fix upload directory permissions
   sudo chown -R $USER:$USER uploads temp
   ```

4. **Build cache issues:**
   ```bash
   # Clear build cache
   docker system prune -a
   docker-compose build --no-cache
   ```

### Service Not Starting

1. Check logs: `docker-compose logs [service_name]`
2. Verify environment variables in `.env`
3. Ensure required files exist (yolov8n.pt, requirements.txt)
4. Check Docker system resources: `docker system df`

### API Not Responding

1. Check if container is running: `docker-compose ps`
2. Test health endpoint: `curl http://localhost:8000/health`
3. Check application logs: `docker-compose logs web`
4. Verify Redis connection: `docker-compose logs redis`

## Production Considerations

For production deployment:

1. **Use production environment variables**
2. **Enable logging aggregation**
3. **Set up monitoring and alerting**
4. **Use external Redis/database services**
5. **Implement proper secrets management**
6. **Configure reverse proxy (Nginx)**
7. **Set up SSL/TLS certificates**

## Performance Tuning

### Worker Scaling
```bash
# Scale workers based on load
docker-compose up -d --scale worker=N
```

### Resource Limits
```yaml
# Add to docker-compose.yml under services
deploy:
  resources:
    limits:
      memory: 2G
      cpus: '1.0'
```

### Redis Optimization
```yaml
# Add to redis service in docker-compose.yml
command: redis-server --maxmemory 256mb --maxmemory-policy allkeys-lru
```
