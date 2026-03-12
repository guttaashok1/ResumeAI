from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class JobSearchRequest(BaseModel):
    target_roles: list[str]
    location: Optional[str] = None
    job_types: list[str] = ["full-time"]
    optimization_job_id: Optional[str] = None


class JobListingResponse(BaseModel):
    id: str
    title: str
    company: str
    location: Optional[str] = None
    is_remote: bool
    job_type: Optional[str] = None
    description_snippet: Optional[str] = None
    apply_url: str
    posted_at: datetime
    match_score: Optional[float] = None
    match_reason: Optional[str] = None

    model_config = {"from_attributes": True}


class JobDigestResponse(BaseModel):
    jobs: list[JobListingResponse]
    total: int
    generated_at: datetime
