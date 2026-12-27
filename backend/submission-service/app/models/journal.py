from sqlalchemy import Boolean, Column, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB

from app.db.database import Base


class Journal(Base):
    __tablename__ = "journals"
    __table_args__ = (UniqueConstraint("teacher_id", "discipline_id", "group_id"),)

    id = Column(Integer, primary_key=True)
    teacher_id = Column(String, nullable=False)
    discipline_id = Column(String, nullable=False)
    group_id = Column(String, nullable=False)
    revision = Column(Integer, nullable=False, default=0)
    mode = Column(String, nullable=False, default="credit")
    threshold = Column(Integer)
    accept_solutions = Column(Boolean, nullable=False, default=True)
    # Map selected task IDs to their maximum points. Null means initial preview.
    limits = Column(JSONB(none_as_null=True))


class Mark(Base):
    __tablename__ = "journal_marks"

    journal_id = Column(Integer, ForeignKey("journals.id", ondelete="CASCADE"), primary_key=True)
    task_id = Column(String, primary_key=True)
    student_id = Column(String, primary_key=True)
    mode = Column(String, primary_key=True)
    value = Column(Integer, nullable=False)
    comment = Column(Text)
