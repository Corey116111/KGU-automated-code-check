from sqlalchemy import Column, String, Text, DateTime, Integer
from sqlalchemy.orm import relationship
from app.db.database import Base
import datetime

class SubmissionModel(Base):
    __tablename__ = "submissions"

    submission_id = Column(String, primary_key=True, index=True)
    task_id = Column(String, nullable=False, index=True)  
    student_id = Column(String, nullable=False, default="u1")
    group_id = Column(String, nullable=False)
    discipline_id = Column(String, nullable=False)
    teacher_id = Column(String, nullable=False)
    task_title = Column(String)
    total = Column(Integer)
    appeal = Column(Text)
    language_code = Column(String, nullable=False)
    source_code = Column(Text, nullable=False)
    status = Column(String, default="pending")  
    verdict = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    results = relationship("SubmissionResultModel", back_populates="submission",
                           order_by="SubmissionResultModel.result_id", cascade="all, delete-orphan")
