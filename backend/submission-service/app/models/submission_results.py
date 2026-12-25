from sqlalchemy import Column, Integer, String, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.db.database import Base

class SubmissionResultModel(Base):
    __tablename__ = "submission_results"

    result_id = Column(Integer, primary_key=True, autoincrement=True)
    submission_id = Column(String, ForeignKey("submissions.submission_id", ondelete="CASCADE"), nullable=False)
    test_id = Column(Integer, nullable=False)
    is_public = Column(Boolean, nullable=False, default=False)
    input_data = Column(Text)
    expected_output = Column(Text)
    comment = Column(Text)
    verdict = Column(String, nullable=False)  
    time_ms = Column(Integer, nullable=True)
    memory_kb = Column(Integer, nullable=True)
    stdout = Column(Text, nullable=True)
    stderr = Column(Text, nullable=True)

    submission = relationship("SubmissionModel", back_populates="results")
