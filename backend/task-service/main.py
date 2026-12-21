from contextlib import asynccontextmanager

from fastapi import FastAPI
from app.api.tasks import router
from db.database import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title='Task Service', description='Микросервис для управления учебными задачами', version='1.0.0', lifespan=lifespan)
app.include_router(router, prefix="/api/tasks")
