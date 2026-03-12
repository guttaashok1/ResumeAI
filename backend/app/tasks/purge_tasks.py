"""Data purge Celery tasks for GDPR compliance."""
import logging
from datetime import datetime, timezone

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.purge_tasks.purge_expired_files")
def purge_expired_files():
    """Delete resume files expired after 90 days."""
    from app.database import SessionLocal
    from app.models.resume import Resume
    from app.services.file_service import delete_file

    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        expired_resumes = db.query(Resume).filter(
            Resume.expires_at <= now,
            Resume.original_s3_key != None,
        ).all()

        purge_count = 0
        for resume in expired_resumes:
            try:
                if resume.original_s3_key:
                    delete_file(resume.original_s3_key)
                    resume.original_s3_key = None
                    purge_count += 1
            except Exception as e:
                logger.warning(f"Failed to delete file {resume.original_s3_key}: {e}")

        db.commit()
        logger.info(f"Purged {purge_count} expired resume files")
    except Exception as e:
        logger.error(f"Purge task failed: {e}")
        db.rollback()
    finally:
        db.close()
