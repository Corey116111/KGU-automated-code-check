from fastapi import FastAPI
from sqlalchemy import text
from app.db.database import Base, engine
from app.models import submissions, submission_results, submission_runs
from app.api.submissions import router as submissions_router

app = FastAPI(title="Submission Service", version="1.0.0")
app.include_router(submissions_router, prefix="/api/submissions", tags=["Submissions"])


@app.on_event("startup")
def create_tables():
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text("""
            ALTER TABLE submissions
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
        conn.execute(text("UPDATE submission_runs SET status='interrupted' WHERE status='running'"))


@app.get("/health")
def health():
    return {"status": "ok"}
