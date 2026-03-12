"""Core optimization pipeline Celery task."""
import asyncio
import logging
from datetime import datetime, timezone

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    name="app.tasks.optimization_tasks.process_optimization_job",
)
def process_optimization_job(self, job_id: str):
    """
    Main optimization pipeline:
    1. Load resume text from DB
    2. Calculate ATS score before
    3. Call Claude to optimize
    4. Calculate ATS score after
    5. Generate PDF + DOCX
    6. Generate interview prep
    7. Upload files to storage
    8. Trigger delivery email
    """
    from app.database import SessionLocal
    from app.models.optimization_job import OptimizationJob
    from app.models.resume import Resume
    from app.models.interview_prep import InterviewPrepSession
    from app.models.user import User
    from app.services.claude_service import optimize_resume, generate_interview_prep
    from app.services.file_service import upload_file, generate_key
    from app.utils.ats_scorer import calculate_ats_score
    from app.utils.pdf_generator import generate_resume_pdf, generate_resume_docx, generate_interview_prep_pdf
    from app.tasks.email_tasks import send_delivery_email_task

    db = SessionLocal()
    try:
        job = db.query(OptimizationJob).filter(OptimizationJob.id == job_id).first()
        if not job:
            logger.error(f"Job {job_id} not found")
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

        # Step 2: ATS score before
        job.ats_score_before = calculate_ats_score(resume_text, job.target_roles)
        db.commit()

        # Step 3: Optimize with Claude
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

        # Step 4: ATS score after
        job.ats_score_after = calculate_ats_score(optimized_text, job.target_roles)
        db.commit()

        # Step 5: Generate files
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

        # Step 6: Generate interview prep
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

        # Step 7: Mark completed
        job.status = "completed"
        job.completed_at = datetime.now(timezone.utc)
        db.commit()

        # Step 8: Send email asynchronously
        send_delivery_email_task.delay(
            job_id=job.id,
            to_email=user.email,
            user_name=user_name,
            target_role=target_role,
            ats_score_before=job.ats_score_before,
            ats_score_after=job.ats_score_after,
            pdf_key=pdf_key,
            docx_key=docx_key,
            prep_pdf_key=prep_pdf_key,
        )

        logger.info(
            f"Job {job_id} completed: ATS {job.ats_score_before}% → {job.ats_score_after}%"
        )

    except Exception as exc:
        logger.error(f"Job {job_id} failed: {exc}", exc_info=True)
        try:
            job = db.query(OptimizationJob).filter(OptimizationJob.id == job_id).first()
            if job:
                job.status = "failed"
                job.error_message = str(exc)[:500]
                db.commit()
        except Exception:
            pass
        raise self.retry(exc=exc)
    finally:
        db.close()
