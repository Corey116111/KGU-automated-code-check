from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.auth import router as auth
from app.bootstrap import initialize
from app.database import engine
from app.management import router as management


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize()
    yield
    engine.dispose()


app = FastAPI(title="User Manage", lifespan=lifespan)
app.include_router(auth, prefix="/api/auth", tags=["Сессии"])
app.include_router(management, prefix="/api", tags=["Пользователи и группы"])


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}
