"""Email delivery Celery tasks."""
import logging
from datetime import datetime, timezone

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    name="app.tasks.email_tasks.send_delivery_email_task",
)
def send_delivery_email_task(
    self,
    job_id: str,
    to_email: str,
    user_name: str,
    target_role: str,
    ats_score_before: float,
    ats_score_after: float,
    pdf_key: str,
    docx_key: str,
    prep_pdf_key: str,
):
    from app.database import SessionLocal
    from app.models.optimization_job import OptimizationJob
    from app.services.email_service import send_delivery_email
    from app.services.file_service import download_file

    db = SessionLocal()
    try:
        pdf_bytes = download_file(pdf_key)
        docx_bytes = download_file(docx_key)
        prep_pdf_bytes = download_file(prep_pdf_key) if prep_pdf_key else b""

        success = send_delivery_email(
            to_email=to_email,
            user_name=user_name,
            target_role=target_role,
            ats_score_before=ats_score_before,
            ats_score_after=ats_score_after,
            pdf_bytes=pdf_bytes,
            docx_bytes=docx_bytes,
            prep_pdf_bytes=prep_pdf_bytes,
        )

        if success:
            job = db.query(OptimizationJob).filter(OptimizationJob.id == job_id).first()
            if job:
                job.email_sent_at = datetime.now(timezone.utc)
                db.commit()
    except Exception as exc:
        logger.error(f"Delivery email failed for job {job_id}: {exc}")
        raise self.retry(exc=exc)
    finally:
        db.close()


@celery_app.task(name="app.tasks.email_tasks.send_daily_digests")
def send_daily_digests():
    """Send daily job digest to all Pro/Career+ users."""
    from app.database import SessionLocal
    from app.models.user import User
    from app.models.job_match import JobMatch
    from app.models.job_listing import JobListing
    from app.services.email_service import send_job_digest_email

    db = SessionLocal()
    try:
        users = db.query(User).filter(
            User.subscription_tier.in_(["pro", "career_plus"]),
            User.email_verified == True,
        ).all()

        sent_count = 0
        for user in users:
            matches = (
                db.query(JobMatch)
                .filter(
                    JobMatch.user_id == user.id,
                    JobMatch.included_in_digest == False,
                )
                .order_by(JobMatch.match_score.desc())
                .limit(10)
                .all()
            )

            if not matches:
                continue

            jobs_data = []
            for match in matches:
                listing = match.job_listing
                jobs_data.append({
                    "title": listing.title,
                    "company": listing.company,
                    "location": listing.location or "Remote",
                    "apply_url": listing.apply_url,
                    "match_score": match.match_score,
                    "match_reason": match.match_reason,
                })
                match.included_in_digest = True

            send_job_digest_email(user.email, user.full_name, jobs_data)
            db.commit()
            sent_count += 1

        logger.info(f"Daily digest sent to {sent_count} users")
    except Exception as e:
        logger.error(f"Daily digest task failed: {e}")
    finally:
        db.close()
