from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.auth import UserResponse
from app.services.file_service import delete_file
from app.models.resume import Resume
from app.models.optimization_job import OptimizationJob

router = APIRouter(prefix="/api/users", tags=["users"])


class UpdateUserRequest(BaseModel):
    full_name: str | None = None
    timezone: str | None = None


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_me(
    req: UpdateUserRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if req.full_name is not None:
        current_user.full_name = req.full_name
    if req.timezone is not None:
        current_user.timezone = req.timezone
    db.commit()
    db.refresh(current_user)
    return current_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """GDPR right to erasure — deletes all user data and files."""
    # Delete all stored files
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).all()
    for resume in resumes:
        if resume.original_s3_key:
            try:
                delete_file(resume.original_s3_key)
            except Exception:
                pass

    jobs = db.query(OptimizationJob).filter(OptimizationJob.user_id == current_user.id).all()
    for job in jobs:
        for key in [job.optimized_pdf_key, job.optimized_docx_key]:
            if key:
                try:
                    delete_file(key)
                except Exception:
                    pass

    # Delete user (cascades to all related records via FK)
    db.delete(current_user)
    db.commit()
