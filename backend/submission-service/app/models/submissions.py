from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.db.database import Base
import datetime

class SubmissionModel(Base):
    __tablename__ = "submissions"

    submission_id = Column(String, primary_key=True, index=True)
    task_id = Column(String, nullable=False, index=True)  
    language_code = Column(String, nullable=False)
    source_code = Column(Text, nullable=False)
    status = Column(String, default="pending")  
    verdict = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    results = relationship("SubmissionResultModel", back_populates="submission", cascade="all, delete-orphan")