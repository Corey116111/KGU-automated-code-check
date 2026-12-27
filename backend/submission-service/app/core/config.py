from pydantic import SecretStr
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql://sub:sub@localhost:5432/submission"
    piston_url: str = "http://localhost:2000/api/v2"
    task_service_url: str = "http://localhost:8000"
    user_manage_url: str = "http://localhost:8002"
    piston_timeout: float = 90
    judge_key_file: str | None = None
    judge_key: SecretStr = SecretStr("")

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
