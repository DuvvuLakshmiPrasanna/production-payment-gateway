#!/bin/bash
cd /app/backend
python -m celery -A app.celery_app:celery_app worker -l info --concurrency=4
