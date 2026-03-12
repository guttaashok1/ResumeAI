import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.database import Base


class InterviewPrepSession(Base):
    __tablename__ = "interview_prep_sessions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    optimization_job_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("optimization_jobs.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    questions_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    tips_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    prep_pdf_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), server_default=func.now(), nullable=False
    )

    # Relationships
    optimization_job: Mapped["OptimizationJob"] = relationship(  # noqa: F821
        "OptimizationJob", back_populates="interview_prep"
    )

    def __repr__(self) -> str:
        return f"<InterviewPrepSession id={self.id}>"
