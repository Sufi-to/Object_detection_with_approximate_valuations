"""
Celery application configuration.
This sets up the task queue system for background processing.
"""
import os
from celery import Celery

# Redis URL for broker and backend - use environment variable for Docker
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

# Create Celery app
celery_app = Celery(
    "orion_africa_images",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=[
        "orion_africa_images.image_processor",
        "orion_africa_images.report_generator",
        "orion_africa_images.external_api_client",
    ]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    result_expires=3600,  # Results expire after 1 hour
)
