from sqlalchemy import Table, Column, String, Integer, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from db.database import Base  


task_languages = Table(
    "task_languages",
    Base.metadata,
    Column("task_id", String(36), ForeignKey("tasks.task_id", ondelete="CASCADE"), primary_key=True),
    Column("language_id", Integer, ForeignKey("languages.language_id", ondelete="CASCADE"), primary_key=True),
)


class TaskModel(Base):
    __tablename__ = "tasks"

    task_id = Column(String, primary_key=True, index=True)
    teacher_id = Column(String, nullable=False)
    discipline_id = Column(String, nullable=False)
    title = Column(String, nullable=False)
    topic = Column(String, nullable=False)
    difficulty = Column(String, nullable=False)
    description = Column(String, nullable=False)
    time_limit = Column(Integer, default=20)
    memory_limit = Column(Integer, default=256)
    archived = Column(Boolean, default=False)

    test_cases = relationship(
        "TestCaseModel",
        order_by="TestCaseModel.test_id",
        back_populates="task",
        cascade="all, delete-orphan"
    )

    allowed_languages = relationship(
        "LanguageModel", 
        secondary=task_languages, back_populates="tasks", order_by="LanguageModel.language_id"
    )
    assignments = relationship("AssignmentModel", cascade="all, delete-orphan")

    @property
    def test_count(self):
        return sum(bool(t.input_data or t.expected_output) for t in self.test_cases)


class AssignmentModel(Base):
    __tablename__ = "task_assignments"

    task_id = Column(String, ForeignKey("tasks.task_id", ondelete="CASCADE"), primary_key=True)
    kind = Column(String, primary_key=True)
    target = Column(String, primary_key=True)
    deadline = Column(DateTime(timezone=True), nullable=False)
