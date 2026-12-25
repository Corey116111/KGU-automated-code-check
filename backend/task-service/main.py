from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text
from app.api.tasks import router, seed_languages
from db.database import Base, engine, SessionLocal


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE test_cases ADD COLUMN IF NOT EXISTS comment TEXT"))
    with SessionLocal.begin() as db:
        seed_languages(db)
    yield


app = FastAPI(title='Task Service', description='Микросервис для управления учебными задачами', version='1.0.0', lifespan=lifespan)
app.include_router(router, prefix="/api/tasks")


@app.get("/health")
def health():
    return {"status": "ok"}
