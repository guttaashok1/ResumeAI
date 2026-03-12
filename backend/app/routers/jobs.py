from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job_listing import JobListing
from app.models.job_match import JobMatch
from app.models.optimization_job import OptimizationJob
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.jobs import JobDigestResponse, JobListingResponse, JobSearchRequest
from app.services.claude_service import score_job_match
from app.services.job_service import fetch_fresh_jobs

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("/search", response_model=list[JobListingResponse])
async def search_jobs(
    req: JobSearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_jobs = await fetch_fresh_jobs(
        target_roles=req.target_roles,
        location=req.location,
        job_types=req.job_types,
    )

    # Get user's latest optimized resume text for scoring
    resume_text = ""
    if req.optimization_job_id:
        job = db.query(OptimizationJob).filter(
            OptimizationJob.id == req.optimization_job_id,
            OptimizationJob.user_id == current_user.id,
        ).first()
        if job:
            resume_text = job.optimized_text or ""

    results: list[JobListingResponse] = []
    for raw in raw_jobs:
        # Upsert job listing
        listing = db.query(JobListing).filter(
            JobListing.external_id == raw["external_id"]
        ).first()
        if not listing:
            from datetime import datetime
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

        # Score against user's resume
        score, reason = None, None
        if resume_text:
            score, reason = await score_job_match(
                resume_text,
                listing.title,
                listing.description_snippet or listing.title,
            )

        results.append(
            JobListingResponse(
                id=listing.id,
                title=listing.title,
                company=listing.company,
                location=listing.location,
                is_remote=listing.is_remote,
                job_type=listing.job_type,
                description_snippet=listing.description_snippet,
                apply_url=listing.apply_url,
                posted_at=listing.posted_at,
                match_score=score,
                match_reason=reason,
            )
        )

    db.commit()

    # Sort by match score if available
    results.sort(key=lambda x: x.match_score or 0, reverse=True)
    return results


@router.get("/digest", response_model=JobDigestResponse)
def get_job_digest(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    matches = (
        db.query(JobMatch)
        .filter(JobMatch.user_id == current_user.id)
        .order_by(JobMatch.match_score.desc())
        .limit(10)
        .all()
    )

    jobs = []
    for match in matches:
        listing = match.job_listing
        jobs.append(
            JobListingResponse(
                id=listing.id,
                title=listing.title,
                company=listing.company,
                location=listing.location,
                is_remote=listing.is_remote,
                job_type=listing.job_type,
                description_snippet=listing.description_snippet,
                apply_url=listing.apply_url,
                posted_at=listing.posted_at,
                match_score=match.match_score,
                match_reason=match.match_reason,
            )
        )

    return JobDigestResponse(
        jobs=jobs,
        total=len(jobs),
        generated_at=datetime.now(timezone.utc),
    )
