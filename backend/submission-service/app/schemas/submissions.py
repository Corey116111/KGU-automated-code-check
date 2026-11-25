from pydantic import BaseModel
from typing import Optional, List

class SubmissionBase(BaseModel):
    task_id: str
    language_code: str
    source_code: str

class SubmissionResultSchema(BaseModel):
    test_id: int
    verdict: str
    time_ms: Optional[int] = None
    memory_kb: Optional[int] = None
    stdout: Optional[str] = None
    stderr: Optional[str] = None

    model_config = {"from_attributes": True}

class Submission(SubmissionBase):
    submission_id: str
    status: str
    verdict: Optional[str] = None
    results: List[SubmissionResultSchema] = []

    model_config = {"from_attributes": True}