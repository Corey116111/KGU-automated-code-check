from typing import Annotated, Optional

from pydantic import BaseModel, StringConstraints

TestComment = Annotated[str, StringConstraints(
    strip_whitespace=True, max_length=2000, pattern=r"^[^\x00]*$",
)]

class TestCaseBase(BaseModel):
    input_data: str       
    expected_output: str     
    comment: TestComment | None = None
    is_public: bool = True      


class TestCase(TestCaseBase):
    test_id: int
    task_id: str
    model_config = {'from_attributes': True}


class TestCaseUpdate(BaseModel):
    input_data: Optional[str] = None 
    expected_output: Optional[str] = None  
    comment: TestComment | None = None
    is_public: Optional[bool] = None      
