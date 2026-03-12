from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "upwell",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.tasks.optimization_tasks",
        "app.tasks.email_tasks",
        "app.tasks.job_tasks",
        "app.tasks.purge_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    result_expires=3600,
    beat_schedule={
        "fetch-jobs-every-2h": {
            "task": "app.tasks.job_tasks.fetch_and_store_jobs",
            "schedule": crontab(minute=0, hour="*/2"),
        },
        "send-daily-digest-7am": {
            "task": "app.tasks.email_tasks.send_daily_digests",
            "schedule": crontab(hour=7, minute=0),
        },
        "purge-expired-files-2am": {
            "task": "app.tasks.purge_tasks.purge_expired_files",
            "schedule": crontab(hour=2, minute=0),
        },
    },
)
