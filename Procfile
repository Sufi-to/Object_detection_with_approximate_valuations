web: cd orion_africa_images && python -m uvicorn api:app --host 0.0.0.0 --port $PORT
worker: cd orion_africa_images && celery -A celery_app worker --loglevel=info
