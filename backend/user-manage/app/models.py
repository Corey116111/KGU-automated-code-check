from uuid import uuid4

from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import relationship

from app.database import Base


class Group(Base):
    __tablename__ = "study_groups"

    group_id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    name = Column(String, unique=True, nullable=False)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('student', 'teacher', 'admin')"),
        CheckConstraint("role = 'student' OR group_id IS NULL"),
    )

    user_id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    username = Column(String, unique=True, nullable=False)
    full_name = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)
    active = Column(Boolean, nullable=False, default=True)
    group_id = Column(String, ForeignKey("study_groups.group_id", ondelete="RESTRICT"), index=True)
    study_group = relationship(Group, lazy="selectin")

    @property
    def group(self):
        return self.study_group.name if self.study_group else None


class LoginSession(Base):
    __tablename__ = "login_sessions"

    token_hash = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), index=True, nullable=False)


class Discipline(Base):
    __tablename__ = "disciplines"

    discipline_id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    name = Column(String, nullable=False, unique=True)


class Teaching(Base):
    __tablename__ = "teacher_groups"
    __table_args__ = (UniqueConstraint("teacher_id", "group_id", "discipline_id"),)

    id = Column(String, primary_key=True, default=lambda: str(uuid4()))
    teacher_id = Column(String, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    group_id = Column(String, ForeignKey("study_groups.group_id", ondelete="RESTRICT"), nullable=False, index=True)
    discipline_id = Column(String, ForeignKey("disciplines.discipline_id", ondelete="RESTRICT"), nullable=False)
    assigned_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
