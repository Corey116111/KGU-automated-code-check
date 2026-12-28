from fastapi import FastAPI
from sqlalchemy import text
from app.db.database import Base, engine
from app.models import submissions, submission_results, submission_runs
from app.api.submissions import router as submissions_router
from app.api.journal import router as journal_router

app = FastAPI(title="Submission Service", version="1.0.0")
app.include_router(journal_router, prefix="/api/submissions/journal", tags=["Журнал"])
app.include_router(submissions_router, prefix="/api/submissions", tags=["Submissions"])


@app.on_event("startup")
def create_tables():
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE journal_marks ADD COLUMN IF NOT EXISTS comment TEXT"))
        conn.execute(text("""
            ALTER TABLE submissions
              ADD COLUMN IF NOT EXISTS group_id VARCHAR NOT NULL DEFAULT '23-ИСбо-1',
              ADD COLUMN IF NOT EXISTS discipline_id VARCHAR NOT NULL DEFAULT 'programming',
              ADD COLUMN IF NOT EXISTS teacher_id VARCHAR NOT NULL DEFAULT 't1',
              ADD COLUMN IF NOT EXISTS student_id VARCHAR NOT NULL DEFAULT 'u1',
              ADD COLUMN IF NOT EXISTS task_title VARCHAR,
              ADD COLUMN IF NOT EXISTS total INTEGER,
              ADD COLUMN IF NOT EXISTS appeal TEXT
        """))
        conn.execute(text("""
            ALTER TABLE submission_results
              ADD COLUMN IF NOT EXISTS is_public BOOLEAN NOT NULL DEFAULT FALSE,
              ADD COLUMN IF NOT EXISTS input_data TEXT,
              ADD COLUMN IF NOT EXISTS expected_output TEXT,
              ADD COLUMN IF NOT EXISTS comment TEXT
        """))
        conn.execute(text("""
            UPDATE submissions SET status='error', verdict='Проверка прервана. Отправьте решение снова.'
            WHERE status IN ('pending', 'running')
        """))
        conn.execute(text("""
            ALTER TABLE submission_runs
              ADD COLUMN IF NOT EXISTS group_id VARCHAR NOT NULL DEFAULT '23-ИСбо-1',
              ADD COLUMN IF NOT EXISTS discipline_id VARCHAR NOT NULL DEFAULT 'programming'
        """))
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_submissions_teaching
            ON submissions (teacher_id, discipline_id, group_id, student_id)
        """))
        conn.execute(text("UPDATE submission_runs SET status='interrupted' WHERE status='running'"))


@app.get("/health")
def health():
    return {"status": "ok"}
