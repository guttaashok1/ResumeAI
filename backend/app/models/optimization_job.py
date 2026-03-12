import uuid
from datetime import datetime
from sqlalchemy import String, Text, DateTime, JSON, ForeignKey, Float, Enum as SAEnum
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.database import Base


class OptimizationJob(Base):
    __tablename__ = "optimization_jobs"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resume_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False
    )

    # Target preferences (stored as JSON for SQLite compatibility)
    target_roles: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    target_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_types: Mapped[list] = mapped_column(JSON, nullable=True, default=list)
    seniority_levels: Mapped[list] = mapped_column(JSON, nullable=True, default=list)
    job_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    intensity: Mapped[str] = mapped_column(
        SAEnum("conservative", "balanced", "aggressive", name="intensity_enum"),
        default="balanced",
        nullable=False,
    )
    sections_to_optimize: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # Status
    status: Mapped[str] = mapped_column(
        SAEnum("pending", "processing", "completed", "failed", name="job_status_enum"),
        default="pending",
        nullable=False,
        index=True,
    )

    # Scores
    ats_score_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    ats_score_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    improvements_json: Mapped[list | None] = mapped_column(JSON, nullable=True)

    # Generated files
    optimized_docx_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    optimized_pdf_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    optimized_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Task tracking
    celery_task_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamps
    email_sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="optimization_jobs")  # noqa: F821
    resume: Mapped["Resume"] = relationship("Resume", back_populates="optimization_jobs")  # noqa: F821
    interview_prep: Mapped["InterviewPrepSession | None"] = relationship(  # noqa: F821
        "InterviewPrepSession", back_populates="optimization_job", uselist=False,
        cascade="all, delete-orphan"
    )
    job_matches: Mapped[list["JobMatch"]] = relationship(  # noqa: F821
        "JobMatch", back_populates="optimization_job", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<OptimizationJob id={self.id} status={self.status}>"
