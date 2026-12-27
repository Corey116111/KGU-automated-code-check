from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text
from app.api.tasks import router, seed_languages
from app.api.auth import init_judge_key
from db.database import Base, engine, SessionLocal


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_judge_key()
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text("""
            ALTER TABLE tasks
              ADD COLUMN IF NOT EXISTS teacher_id VARCHAR NOT NULL DEFAULT 't1',
              ADD COLUMN IF NOT EXISTS discipline_id VARCHAR NOT NULL DEFAULT 'programming'
        """))
        conn.execute(text("ALTER TABLE test_cases ADD COLUMN IF NOT EXISTS comment TEXT"))
    with SessionLocal.begin() as db:
        seed_languages(db)
    yield


app = FastAPI(title='Task Service', description='Микросервис для управления учебными задачами', version='1.0.0', lifespan=lifespan)
app.include_router(router, prefix="/api/tasks")


@app.get("/health")
def health():
    return {"status": "ok"}
