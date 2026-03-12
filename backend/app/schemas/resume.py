from pydantic import BaseModel
from datetime import datetime


class ResumeUploadResponse(BaseModel):
    resume_id: str
    filename: str
    file_type: str
    text_preview: str
    character_count: int
    message: str = "Resume uploaded and parsed successfully"


class ResumePasteRequest(BaseModel):
    text: str
    filename: str = "pasted_resume.txt"


class ResumeResponse(BaseModel):
    id: str
    original_filename: str
    file_type: str
    created_at: datetime
    parsed_json: dict | None = None

    model_config = {"from_attributes": True}
