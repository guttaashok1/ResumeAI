"""
Email service — logs to console in mock mode, uses Resend API in prod.
Set USE_MOCK_EMAIL=false and provide RESEND_API_KEY to send real emails.
"""
import logging
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from app.config import settings

logger = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent.parent.parent / "templates"


def _get_jinja_env() -> Environment:
    return Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=True)


def send_delivery_email(
    to_email: str,
    user_name: str,
    target_role: str,
    ats_score_before: float,
    ats_score_after: float,
    pdf_bytes: bytes,
    docx_bytes: bytes,
    prep_pdf_bytes: bytes,
) -> bool:
    """Send optimization delivery email with all attachments."""
    env = _get_jinja_env()
    template = env.get_template("delivery_email.html")
    html = template.render(
        user_name=user_name,
        target_role=target_role,
        ats_score_before=ats_score_before,
        ats_score_after=ats_score_after,
        score_improvement=round(ats_score_after - ats_score_before, 1),
    )

    if settings.use_mock_email:
        logger.info(
            f"[MOCK EMAIL] Delivery email to {to_email}\n"
            f"  Subject: Your Optimized Resume for {target_role} is Ready!\n"
            f"  ATS Score: {ats_score_before}% → {ats_score_after}%\n"
            f"  Attachments: resume.pdf ({len(pdf_bytes)} bytes), "
            f"resume.docx ({len(docx_bytes)} bytes), "
            f"interview_prep.pdf ({len(prep_pdf_bytes)} bytes)"
        )
        return True

    try:
        import resend
        import base64

        resend.api_key = settings.resend_api_key
        params = {
            "from": settings.from_email,
            "to": [to_email],
            "subject": f"Your Optimized Resume for {target_role} is Ready!",
            "html": html,
            "attachments": [
                {
                    "filename": f"optimized_resume_{target_role.replace(' ', '_')}.pdf",
                    "content": list(pdf_bytes),
                },
                {
                    "filename": f"optimized_resume_{target_role.replace(' ', '_')}.docx",
                    "content": list(docx_bytes),
                },
                {
                    "filename": "interview_prep_guide.pdf",
                    "content": list(prep_pdf_bytes),
                },
            ],
        }
        resend.Emails.send(params)
        return True
    except Exception as e:
        logger.error(f"Email delivery failed: {e}")
        return False


def send_job_digest_email(
    to_email: str,
    user_name: str,
    jobs: list[dict],
) -> bool:
    """Send daily job digest with top 10 matches."""
    env = _get_jinja_env()
    template = env.get_template("job_digest_email.html")
    html = template.render(user_name=user_name, jobs=jobs)

    if settings.use_mock_email:
        logger.info(
            f"[MOCK EMAIL] Job digest to {to_email}\n"
            f"  {len(jobs)} jobs included\n"
            f"  Top job: {jobs[0]['title'] if jobs else 'N/A'}"
        )
        return True

    try:
        import resend
        resend.api_key = settings.resend_api_key
        resend.Emails.send({
            "from": settings.from_email,
            "to": [to_email],
            "subject": f"Your Daily Job Digest — {len(jobs)} Fresh Matches",
            "html": html,
        })
        return True
    except Exception as e:
        logger.error(f"Job digest email failed: {e}")
        return False


def send_verification_email(to_email: str, user_name: str, token: str) -> bool:
    """Send email verification link."""
    verify_url = f"{settings.frontend_url}/verify-email?token={token}"

    if settings.use_mock_email:
        logger.info(
            f"[MOCK EMAIL] Verification email to {to_email}\n"
            f"  Verify URL: {verify_url}"
        )
        return True

    try:
        import resend
        resend.api_key = settings.resend_api_key
        resend.Emails.send({
            "from": settings.from_email,
            "to": [to_email],
            "subject": "Verify your Upwell account",
            "html": f"""
            <h2>Welcome to Upwell, {user_name}!</h2>
            <p>Click the link below to verify your email address:</p>
            <a href="{verify_url}" style="background:#2563eb;color:white;padding:12px 24px;border-radius:6px;text-decoration:none;">
              Verify Email
            </a>
            <p>This link expires in 24 hours.</p>
            """,
        })
        return True
    except Exception as e:
        logger.error(f"Verification email failed: {e}")
        return False


def send_password_reset_email(to_email: str, user_name: str, token: str) -> bool:
    """Send password reset link."""
    reset_url = f"{settings.frontend_url}/reset-password?token={token}"

    if settings.use_mock_email:
        logger.info(
            f"[MOCK EMAIL] Password reset to {to_email}\n"
            f"  Reset URL: {reset_url}"
        )
        return True

    try:
        import resend
        resend.api_key = settings.resend_api_key
        resend.Emails.send({
            "from": settings.from_email,
            "to": [to_email],
            "subject": "Reset your Upwell password",
            "html": f"""
            <h2>Password Reset Request</h2>
            <p>Hi {user_name}, click below to reset your password:</p>
            <a href="{reset_url}" style="background:#2563eb;color:white;padding:12px 24px;border-radius:6px;text-decoration:none;">
              Reset Password
            </a>
            <p>This link expires in 1 hour. If you didn't request this, ignore this email.</p>
            """,
        })
        return True
    except Exception as e:
        logger.error(f"Password reset email failed: {e}")
        return False
