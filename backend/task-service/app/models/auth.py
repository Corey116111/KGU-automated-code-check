from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, String

from db.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('student', 'teacher')"),)

    user_id = Column(String, primary_key=True)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)
    group = Column(String)


class LoginSession(Base):
    __tablename__ = "login_sessions"

    token_hash = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    expires_at = Column(DateTime(timezone=True), index=True, nullable=False)
