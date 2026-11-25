from fastapi import FastAPI
from db.database import Base, engine

import app.models.tasks       
import app.models.tests      
import app.models.language    

from app.api.tasks import router

app = FastAPI(
    title='Task Service',
    description='Микросервис для управления учебными задачами',
    version='1.0.0',
)
app.include_router(router, prefix="/api/tasks")

Base.metadata.create_all(bind=engine)