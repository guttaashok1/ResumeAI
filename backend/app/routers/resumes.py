from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.resume import Resume
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.resume import ResumePasteRequest, ResumeResponse, ResumeUploadResponse
from app.services.claude_service import parse_resume
from app.services.file_service import generate_key, upload_file
from app.utils.resume_parser import extract_text

router = APIRouter(prefix="/api/resumes", tags=["resumes"])

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


@router.post("/upload", response_model=ResumeUploadResponse)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Validate file extension
    filename = file.filename or "resume.pdf"
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type not supported. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # Read and size check
    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File size exceeds 10 MB limit")

    # Extract text
    text, file_type = extract_text(file_bytes, filename)
    if not text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from file")

    # Upload original to storage
    storage_key = generate_key("originals", current_user.id, file_type)
    upload_file(file_bytes, storage_key, file.content_type or "application/octet-stream")

    # Parse with Claude
    parsed = await parse_resume(text)

    # Save to DB
    resume = Resume(
        user_id=current_user.id,
        original_filename=filename,
        original_text=text,
        parsed_json=parsed,
        original_s3_key=storage_key,
        file_type=file_type,
        expires_at=datetime.now(timezone.utc) + timedelta(days=90),
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    return ResumeUploadResponse(
        resume_id=resume.id,
        filename=filename,
        file_type=file_type,
        text_preview=text[:200] + "..." if len(text) > 200 else text,
        character_count=len(text),
    )


@router.post("/paste", response_model=ResumeUploadResponse)
async def paste_resume(
    req: ResumePasteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    text = req.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Resume text cannot be empty")
    if len(text) > 50000:
        raise HTTPException(status_code=400, detail="Text exceeds 50,000 character limit")

    parsed = await parse_resume(text)

    resume = Resume(
        user_id=current_user.id,
        original_filename=req.filename,
        original_text=text,
        parsed_json=parsed,
        file_type="txt",
        expires_at=datetime.now(timezone.utc) + timedelta(days=90),
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    return ResumeUploadResponse(
        resume_id=resume.id,
        filename=req.filename,
        file_type="txt",
        text_preview=text[:200] + "..." if len(text) > 200 else text,
        character_count=len(text),
    )


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(
        Resume.id == resume_id, Resume.user_id == current_user.id
    ).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume
