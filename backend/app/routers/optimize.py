import asyncio
import logging
import threading
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.database import get_db
from app.models.optimization_job import OptimizationJob
from app.models.resume import Resume
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.optimize import (
    HistoryItem,
    InterviewPrepResponse,
    OptimizeRequest,
    OptimizeResponse,
    OptimizeStatusResponse,
)
from app.services.stripe_service import can_optimize

router = APIRouter(prefix="/api", tags=["optimize"])


@router.post("/optimize", response_model=OptimizeResponse, status_code=status.HTTP_202_ACCEPTED)
def start_optimization(
    req: OptimizeRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Check tier limits
    if not can_optimize(current_user.optimizations_this_month, current_user.subscription_tier):
        raise HTTPException(
            status_code=403,
            detail={
                "error": "optimization_limit_reached",
                "message": "Free tier limit of 3 optimizations/month reached. Upgrade to Pro for unlimited.",
                "upgrade_required": True,
            },
        )

    # Verify resume belongs to user
    resume = db.query(Resume).filter(
        Resume.id == req.resume_id, Resume.user_id == current_user.id
    ).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    # Create job record
    job = OptimizationJob(
        user_id=current_user.id,
        resume_id=req.resume_id,
        target_roles=req.target_roles,
        target_location=req.target_location,
        job_types=req.job_types,
        seniority_levels=req.seniority_levels,
        job_description=req.job_description,
        intensity=req.intensity,
        sections_to_optimize=req.sections_to_optimize,
        status="pending",
    )
    db.add(job)

    # Increment usage counter
    current_user.optimizations_this_month += 1
    db.commit()
    db.refresh(job)

    # Queue Celery task; fall back to FastAPI BackgroundTask when Celery is absent
    try:
        from app.tasks.optimization_tasks import process_optimization_job
        task = process_optimization_job.delay(job.id)
        job.celery_task_id = task.id
        db.commit()
    except Exception as e:
        logger.warning(f"Celery unavailable — running pipeline in background thread: {e}")
        background_tasks.add_task(_run_pipeline_sync, job.id)

    return OptimizeResponse(job_id=job.id, status="pending")


def _run_pipeline_sync(job_id: str) -> None:
    """
    Synchronous pipeline fallback used when Celery is not available.
    Runs all 8 optimization steps inside a FastAPI BackgroundTask.
    """
    from app.database import SessionLocal
    from app.models.optimization_job import OptimizationJob
    from app.models.resume import Resume
    from app.models.user import User
    from app.models.interview_prep import InterviewPrepSession
    from app.services.claude_service import optimize_resume, generate_interview_prep
    from app.services.file_service import upload_file, generate_key
    from app.services.email_service import send_delivery_email
    from app.utils.ats_scorer import calculate_ats_score
    from app.utils.pdf_generator import generate_resume_pdf, generate_resume_docx, generate_interview_prep_pdf

    db = SessionLocal()
    try:
        job = db.query(OptimizationJob).filter(OptimizationJob.id == job_id).first()
        if not job:
            return

        job.status = "processing"
        db.commit()

        resume = db.query(Resume).filter(Resume.id == job.resume_id).first()
        user = db.query(User).filter(User.id == job.user_id).first()
        if not resume or not user:
            job.status = "failed"
            job.error_message = "Resume or user not found"
            db.commit()
            return

        resume_text = resume.original_text

        # ATS score before
        job.ats_score_before = calculate_ats_score(resume_text, job.target_roles)
        db.commit()

        # Optimize with Claude (mock or real)
        optimized_text = asyncio.run(
            optimize_resume(
                resume_text=resume_text,
                target_roles=job.target_roles,
                intensity=job.intensity,
                sections=job.sections_to_optimize,
                job_description=job.job_description,
            )
        )
        job.optimized_text = optimized_text

        # ATS score after
        job.ats_score_after = calculate_ats_score(optimized_text, job.target_roles)
        db.commit()

        # Generate PDF + DOCX
        user_name = resume.parsed_json.get("name", user.full_name) if resume.parsed_json else user.full_name
        target_role = job.target_roles[0] if job.target_roles else "Target Role"

        pdf_bytes = generate_resume_pdf(optimized_text, user_name, target_role)
        docx_bytes = generate_resume_docx(optimized_text, user_name)

        pdf_key = generate_key("resumes", job.user_id, "pdf")
        docx_key = generate_key("resumes", job.user_id, "docx")
        upload_file(pdf_bytes, pdf_key, "application/pdf")
        upload_file(docx_bytes, docx_key, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")

        job.optimized_pdf_key = pdf_key
        job.optimized_docx_key = docx_key
        db.commit()

        # Generate interview prep
        questions, tips = asyncio.run(
            generate_interview_prep(
                resume_text=optimized_text,
                target_roles=job.target_roles,
                job_description=job.job_description,
            )
        )
        prep_pdf_bytes = generate_interview_prep_pdf(questions, tips, user_name, target_role)
        prep_pdf_key = generate_key("prep", job.user_id, "pdf")
        upload_file(prep_pdf_bytes, prep_pdf_key, "application/pdf")

        prep_session = InterviewPrepSession(
            optimization_job_id=job.id,
            user_id=job.user_id,
            questions_json=questions,
            tips_json=tips,
            prep_pdf_key=prep_pdf_key,
        )
        db.add(prep_session)

        job.status = "completed"
        job.completed_at = datetime.now(timezone.utc)
        db.commit()

        # Send email (mock logs to console in dev)
        send_delivery_email(
            to_email=user.email,
            user_name=user_name,
            target_role=target_role,
            ats_score_before=job.ats_score_before,
            ats_score_after=job.ats_score_after,
            pdf_bytes=pdf_bytes,
            docx_bytes=docx_bytes,
            prep_pdf_bytes=prep_pdf_bytes,
        )
        logger.info(f"[sync] Job {job_id} completed: {job.ats_score_before}% → {job.ats_score_after}%")

    except Exception as exc:
        logger.error(f"[sync] Job {job_id} failed: {exc}", exc_info=True)
        try:
            job = db.query(OptimizationJob).filter(OptimizationJob.id == job_id).first()
            if job:
                job.status = "failed"
                job.error_message = str(exc)[:500]
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


@router.get("/optimize/{job_id}", response_model=OptimizeStatusResponse)
def get_optimization_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(OptimizationJob).filter(
        OptimizationJob.id == job_id, OptimizationJob.user_id == current_user.id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Optimization job not found")

    score_improvement = None
    if job.ats_score_before is not None and job.ats_score_after is not None:
        score_improvement = round(job.ats_score_after - job.ats_score_before, 1)

    return OptimizeStatusResponse(
        job_id=job.id,
        status=job.status,
        ats_score_before=job.ats_score_before,
        ats_score_after=job.ats_score_after,
        score_improvement=score_improvement,
        email_sent_at=job.email_sent_at,
        error_message=job.error_message,
        created_at=job.created_at,
        completed_at=job.completed_at,
    )


@router.get("/optimize/{job_id}/download")
def download_optimized_resume(
    job_id: str,
    format: str = "pdf",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = db.query(OptimizationJob).filter(
        OptimizationJob.id == job_id, OptimizationJob.user_id == current_user.id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != "completed":
        raise HTTPException(status_code=400, detail="Optimization not yet completed")

    from app.services.file_service import download_file

    if format == "pdf" and job.optimized_pdf_key:
        data = download_file(job.optimized_pdf_key)
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="optimized_resume.pdf"'},
        )
    elif format == "docx" and job.optimized_docx_key:
        data = download_file(job.optimized_docx_key)
        return Response(
            content=data,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="optimized_resume.docx"'},
        )
    else:
        raise HTTPException(status_code=404, detail=f"File format '{format}' not available")


@router.get("/history", response_model=list[HistoryItem])
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 20,
    offset: int = 0,
):
    jobs = (
        db.query(OptimizationJob)
        .filter(OptimizationJob.user_id == current_user.id)
        .order_by(OptimizationJob.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        HistoryItem(
            job_id=j.id,
            target_roles=j.target_roles,
            status=j.status,
            ats_score_before=j.ats_score_before,
            ats_score_after=j.ats_score_after,
            created_at=j.created_at,
            completed_at=j.completed_at,
            has_pdf=bool(j.optimized_pdf_key),
            has_docx=bool(j.optimized_docx_key),
        )
        for j in jobs
    ]


@router.get("/optimize/{job_id}/interview-prep", response_model=InterviewPrepResponse)
def get_interview_prep(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models.interview_prep import InterviewPrepSession

    job = db.query(OptimizationJob).filter(
        OptimizationJob.id == job_id, OptimizationJob.user_id == current_user.id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    prep = db.query(InterviewPrepSession).filter(
        InterviewPrepSession.optimization_job_id == job_id
    ).first()
    if not prep:
        raise HTTPException(status_code=404, detail="Interview prep not yet generated")

    return InterviewPrepResponse(questions=prep.questions_json, tips=prep.tips_json)
