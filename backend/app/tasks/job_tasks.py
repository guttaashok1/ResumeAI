"""Job fetching and scoring Celery tasks."""
import asyncio
import logging
from datetime import datetime, timezone

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.job_tasks.fetch_and_store_jobs")
def fetch_and_store_jobs():
    """Fetch fresh job listings and score them against active users."""
    from app.database import SessionLocal
    from app.models.user import User
    from app.models.optimization_job import OptimizationJob
    from app.models.job_listing import JobListing
    from app.models.job_match import JobMatch
    from app.services.job_service import fetch_fresh_jobs
    from app.services.claude_service import score_job_match

    db = SessionLocal()
    try:
        # Get users with recent optimizations
        active_users = db.query(User).filter(
            User.email_verified == True,
        ).all()

        total_new = 0
        for user in active_users:
            # Get user's most recent completed optimization
            latest_job = (
                db.query(OptimizationJob)
                .filter(
                    OptimizationJob.user_id == user.id,
                    OptimizationJob.status == "completed",
                )
                .order_by(OptimizationJob.completed_at.desc())
                .first()
            )

            if not latest_job or not latest_job.optimized_text:
                continue

            target_roles = latest_job.target_roles
            raw_jobs = asyncio.run(fetch_fresh_jobs(target_roles=target_roles))

            for raw in raw_jobs:
                # Upsert listing
                listing = db.query(JobListing).filter(
                    JobListing.external_id == raw["external_id"]
                ).first()

                if not listing:
                    posted_at = raw.get("posted_at")
                    if isinstance(posted_at, str):
                        posted_at = datetime.fromisoformat(posted_at.replace("Z", "+00:00"))
                    listing = JobListing(
                        external_id=raw["external_id"],
                        source=raw["source"],
                        title=raw["title"],
                        company=raw["company"],
                        location=raw.get("location"),
                        is_remote=raw.get("is_remote", False),
                        job_type=raw.get("job_type"),
                        description_snippet=raw.get("description_snippet"),
                        apply_url=raw["apply_url"],
                        posted_at=posted_at or datetime.now(timezone.utc),
                    )
                    db.add(listing)
                    db.flush()
                    total_new += 1

                # Skip if already scored for this user+job
                existing_match = db.query(JobMatch).filter(
                    JobMatch.user_id == user.id,
                    JobMatch.job_listing_id == listing.id,
                ).first()
                if existing_match:
                    continue

                # Score
                score, reason = asyncio.run(
                    score_job_match(
                        latest_job.optimized_text,
                        listing.title,
                        listing.description_snippet or listing.title,
                    )
                )

                match = JobMatch(
                    user_id=user.id,
                    job_listing_id=listing.id,
                    optimization_job_id=latest_job.id,
                    match_score=score,
                    match_reason=reason,
                )
                db.add(match)

            db.commit()

        logger.info(f"Job fetch complete: {total_new} new listings stored")
    except Exception as e:
        logger.error(f"Job fetch task failed: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()
