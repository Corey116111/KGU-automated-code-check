from fastapi import FastAPI
from app.db.database import Base, engine
from app.models import submissions, submission_results
from app.api.submissions import router as submissions_router

app = FastAPI(title="Submission Service", version="1.0.0")
app.include_router(submissions_router, prefix="/api/submissions", tags=["Submissions"])


@app.on_event("startup")
def create_tables():
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "ok"}
