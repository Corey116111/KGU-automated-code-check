"""Initialize a new user database. Only the one-off import job sees the old database."""
import os

from sqlalchemy import create_engine, select, text
from sqlalchemy.dialects.postgresql import insert

from app.auth import new_hash
from app.database import Base, SessionLocal, engine
from app.models import Discipline, Group, LoginSession, Teaching, User


def import_legacy(db, url):
    source = create_engine(url)
    try:
        with source.connect() as conn:
            conn.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
            if not conn.scalar(text("SELECT to_regclass('public.users')")):
                return
            rows = conn.execute(text('SELECT user_id, username, password_hash, role, "group" FROM users')).mappings().all()
            # Old task assignments use the original group name as their permanent key.
            groups = {r["group"] for r in rows if r["group"]}
            if conn.scalar(text("SELECT to_regclass('public.task_assignments')")):
                groups.update(conn.scalars(text("SELECT DISTINCT target FROM task_assignments WHERE kind='group'")))
            db.add_all(Group(group_id=name, name=name) for name in sorted(groups))
            db.flush()
            for row in rows:
                db.add(User(user_id=row["user_id"], username=row["username"], full_name=row["username"],
                            password_hash=row["password_hash"], role=row["role"], group_id=row["group"]))
            db.flush()
            if conn.scalar(text("SELECT to_regclass('public.login_sessions')")):
                sessions = conn.execute(text(
                    "SELECT token_hash, user_id, expires_at FROM login_sessions WHERE expires_at > now()"
                ))
                db.add_all(LoginSession(**row) for row in sessions.mappings())
    finally:
        source.dispose()


def initialize(legacy_url=None):
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        name = "23-ИСбо-1"
        if not db.scalar(select(User.user_id).limit(1)):
            if legacy_url:
                import_legacy(db, legacy_url)
            if not db.scalar(select(User.user_id).limit(1)):
                db.add(Group(group_id=name, name=name))
                db.flush()
                db.add_all([
                    User(user_id="u1", username="student", full_name="Студент", role="student",
                         group_id=name, password_hash=new_hash("student123")),
                    User(user_id="t1", username="teacher", full_name="Преподаватель", role="teacher",
                         password_hash=new_hash("teacher123")),
                ])
            db.add(User(user_id="a1", username="admin", full_name="Администратор", role="admin",
                        password_hash=new_hash("admin123")))
            db.flush()
        # Never recreate an assignment that an administrator has removed.
        created = db.scalar(insert(Discipline).values(discipline_id="programming", name="Программирование")
                            .on_conflict_do_nothing().returning(Discipline.discipline_id))
        if created and db.get(Group, name) and db.scalar(
            select(User.user_id).where(User.user_id == "t1", User.role == "teacher")
        ):
            db.add(Teaching(teacher_id="t1", group_id=name, discipline_id=created))


if __name__ == "__main__":
    initialize(os.getenv("LEGACY_DB_URL"))
