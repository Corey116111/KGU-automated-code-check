from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql://sub:sub@localhost:5432/submission"
    judge0_url: str = "http://localhost:2358"
    task_service_url: str = "http://localhost:8000"
    judge0_timeout: int = 30
    poll_interval: float = 0.5
    max_poll_attempts: int = 60

    class Config:
        env_file = ".env"

settings = Settings()