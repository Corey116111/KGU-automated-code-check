from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field, StringConstraints, model_validator
from app.schemas.tests import TestCaseBase, TestCase
from app.schemas.language import Language

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
TimeLimit = Annotated[int, Field(ge=1, le=20)]
MemoryLimit = Annotated[int, Field(ge=1, le=500)]


class Assignment(BaseModel):
    kind: Literal["student", "group"]
    target: Text
    deadline: AwareDatetime

    model_config = {"from_attributes": True}


class NewTest(TestCaseBase):
    @model_validator(mode="after")
    def require_data(self):
        if not (self.input_data or self.expected_output):
            raise ValueError("Заполните входные данные или ожидаемый ответ")
        return self


class TestDraft(NewTest):
    test_id: int | None = None


class TaskBase(BaseModel):
    discipline_id: Text = "programming"
    title: Text
    topic: Text
    difficulty: Text
    description: Description
    time_limit: TimeLimit = 20
    memory_limit: MemoryLimit = 256
    archived: bool = False


class TaskCreate(TaskBase):
    test_cases: list[NewTest] = Field(min_length=1)
    language_codes: list[Text] = Field(default=["python"], min_length=1)


class Task(TaskBase):
    task_id: str
    teacher_id: str
    discipline_name: str | None = None
    test_cases: list[TestCase]
    allowed_languages: list[Language]
    assignments: list[Assignment]
    test_count: int

    model_config = {"from_attributes": True}


class TaskUpdate(BaseModel):
    discipline_id: Text | None = None
    title: Text | None = None
    topic: Text | None = None
    difficulty: Text | None = None
    description: Description | None = None
    time_limit: TimeLimit | None = None
    memory_limit: MemoryLimit | None = None
    archived: bool | None = None
    test_cases: list[TestDraft] | None = Field(default=None, min_length=1)
    language_codes: list[Text] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def reject_nulls(self):
        if None in self.model_dump(exclude_unset=True).values():
            raise ValueError("Поля задания не могут быть null")
        return self
