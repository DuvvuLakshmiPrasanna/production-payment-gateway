from celery import Celery
from app.config import settings
import logging

celery_app = Celery(
    "payment_gateway",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,
    task_soft_time_limit=25 * 60,
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
    result_expires=3600,
)

# Import tasks to ensure they are registered with celery
from app import tasks  # noqa: F401

logger = logging.getLogger(__name__)
