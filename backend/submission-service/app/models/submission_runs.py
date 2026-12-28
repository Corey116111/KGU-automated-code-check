from uuid import uuid4

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String, Text

from app.db.database import Base


class SubmissionRunModel(Base):
    __tablename__ = "submission_runs"
    __table_args__ = (
        Index("ix_submission_runs_scope", "student_id", "task_id", "submission_id"),
    )

    run_id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    submission_id = Column(
        String, ForeignKey("submissions.submission_id", ondelete="CASCADE"), index=True,
    )
    student_id = Column(String, nullable=False)
    group_id = Column(String, nullable=False)
    discipline_id = Column(String, nullable=False)
    task_id = Column(String, nullable=False)
    language_code = Column(String, nullable=False)
    source_code = Column(Text, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=False)
    finished_at = Column(DateTime(timezone=True))
    duration_ms = Column(Integer)
    time_ms = Column(Integer)
    matches_public_input = Column(Boolean, nullable=False)
    status = Column(String, nullable=False, default="running")
    verdict = Column(String)
