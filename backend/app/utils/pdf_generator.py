import logging
import os
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

logger = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent.parent.parent / "templates"


def _get_jinja_env() -> Environment:
    return Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=True)


def generate_resume_pdf(optimized_text: str, user_name: str, target_role: str) -> bytes:
    """Generate a PDF resume from optimized text using WeasyPrint."""
    try:
        from weasyprint import HTML
        env = _get_jinja_env()
        template = env.get_template("resume_pdf.html")
        html_content = template.render(
            optimized_text=optimized_text,
            user_name=user_name,
            target_role=target_role,
        )
        pdf_bytes = HTML(string=html_content).write_pdf()
        return pdf_bytes
    except Exception as e:
        logger.error(f"PDF generation failed: {e}")
        # Return a minimal PDF fallback
        return _minimal_pdf(optimized_text, user_name)


def generate_interview_prep_pdf(
    questions: list,
    tips: list,
    user_name: str,
    target_role: str,
) -> bytes:
    """Generate interview prep PDF."""
    try:
        from weasyprint import HTML
        env = _get_jinja_env()
        template = env.get_template("interview_prep_pdf.html")
        html_content = template.render(
            questions=questions,
            tips=tips,
            user_name=user_name,
            target_role=target_role,
        )
        return HTML(string=html_content).write_pdf()
    except Exception as e:
        logger.error(f"Interview prep PDF generation failed: {e}")
        return b""


def generate_resume_docx(optimized_text: str, user_name: str) -> bytes:
    """Generate a DOCX resume from optimized text."""
    try:
        from docx import Document
        from docx.shared import Pt
        import io

        doc = Document()
        doc.core_properties.author = user_name

        # Title
        title = doc.add_heading(user_name, 0)

        # Split text into sections and add paragraphs
        lines = optimized_text.split("\n")
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if line.isupper() and len(line) < 50:
                doc.add_heading(line, level=1)
            elif line.startswith("•") or line.startswith("-"):
                para = doc.add_paragraph(line.lstrip("•- "), style="List Bullet")
            else:
                doc.add_paragraph(line)

        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()
    except Exception as e:
        logger.error(f"DOCX generation failed: {e}")
        return b""


def _minimal_pdf(text: str, name: str) -> bytes:
    """Fallback: generate a very simple PDF without WeasyPrint."""
    try:
        from weasyprint import HTML
        html = f"<html><body><pre style='font-family:Arial'>{name}\n\n{text}</pre></body></html>"
        return HTML(string=html).write_pdf()
    except Exception:
        return b""
