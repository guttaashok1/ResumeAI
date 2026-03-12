from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class OptimizeRequest(BaseModel):
    resume_id: str
    target_roles: list[str] = Field(min_length=1, max_length=5)
    target_location: Optional[str] = None
    job_types: list[str] = ["full-time"]
    seniority_levels: list[str] = ["mid"]
    job_description: Optional[str] = None
    intensity: str = Field(default="balanced", pattern="^(conservative|balanced|aggressive)$")
    sections_to_optimize: list[str] = ["summary", "experience", "skills"]


class OptimizeResponse(BaseModel):
    job_id: str
    status: str
    message: str = "Optimization job queued successfully"


class OptimizeStatusResponse(BaseModel):
    job_id: str
    status: str
    ats_score_before: Optional[float] = None
    ats_score_after: Optional[float] = None
    score_improvement: Optional[float] = None
    email_sent_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class HistoryItem(BaseModel):
    job_id: str
    target_roles: list
    status: str
    ats_score_before: Optional[float] = None
    ats_score_after: Optional[float] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    has_pdf: bool
    has_docx: bool

    model_config = {"from_attributes": True}


class InterviewPrepResponse(BaseModel):
    questions: list[dict]
    tips: list[str]

    model_config = {"from_attributes": True}
