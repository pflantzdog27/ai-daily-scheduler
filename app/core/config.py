from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = Field(default="AI Daily Scheduler")
    environment: str = Field(default="development")
    debug: bool = Field(default=True)

    # OpenAI / LLM
    openai_api_key: str | None = None

    # Database
    database_url: str | None = None  # e.g. postgresql+asyncpg://user:pass@host:5432/db

    # Redis / Celery
    redis_url: str | None = None  # e.g. redis://localhost:6379/0

    # Auth
    jwt_secret_key: str = Field(default="dev-secret")
    jwt_algorithm: str = Field(default="HS256")
    jwt_expire_minutes: int = Field(default=60 * 24)

    class Config:
        env_file = ".env"


settings = Settings()
