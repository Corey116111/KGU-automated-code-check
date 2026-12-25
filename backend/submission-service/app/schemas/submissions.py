from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator

Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class SubmissionBase(BaseModel):
    task_id: Identifier
    language_code: Identifier
    source_code: str = Field(max_length=100000)
    student_id: Identifier = "u1"
    group: Identifier = "23-ИСбо-1"

    @field_validator("source_code")
    @classmethod
    def validate_source(cls, code):
        if not code.strip() or "\x00" in code:
            raise ValueError("Введите исходный код без нулевых символов")
        return code


class Run(SubmissionBase):
    stdin: str = Field(default="", max_length=100000)


class Appeal(BaseModel):
    comment: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class Result(BaseModel):
    test_id: int
    verdict: str
    time_ms: int | None
    memory_kb: int | None
    is_public: bool
    input_data: str | None
    expected_output: str | None
    comment: str | None = None
    stdout: str | None
    stderr: str | None

    model_config = {"from_attributes": True}


class Summary(BaseModel):
    submission_id: str
    task_id: str
    task_title: str | None
    student_id: str
    created_at: datetime
    language_code: str
    status: Literal["pending", "running", "done", "error"]
    verdict: str | None
    total: int | None
    appeal: str | None

    model_config = {"from_attributes": True}


class Submission(Summary):
    source_code: str
    results: list[Result]
