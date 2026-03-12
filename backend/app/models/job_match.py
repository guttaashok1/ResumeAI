import uuid
from datetime import datetime
from sqlalchemy import String, Text, DateTime, Boolean, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from app.database import Base


class JobMatch(Base):
    __tablename__ = "job_matches"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_listing_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("job_listings.id", ondelete="CASCADE"), nullable=False
    )
    optimization_job_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("optimization_jobs.id", ondelete="CASCADE"), nullable=False
    )
    match_score: Mapped[float] = mapped_column(Float, nullable=False)
    match_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    included_in_digest: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    scored_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), server_default=func.now(), nullable=False
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="job_matches")  # noqa: F821
    job_listing: Mapped["JobListing"] = relationship("JobListing", back_populates="job_matches")  # noqa: F821
    optimization_job: Mapped["OptimizationJob"] = relationship(  # noqa: F821
        "OptimizationJob", back_populates="job_matches"
    )

    def __repr__(self) -> str:
        return f"<JobMatch id={self.id} score={self.match_score}>"
