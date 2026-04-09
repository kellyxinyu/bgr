from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://user:password@localhost:5432/boardgames"
    redis_url: str = "redis://localhost:6379"
    openai_api_key: str = ""
    secret_key: str = "change-me"
    backend_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:3000"
    embedding_model: str = "text-embedding-3-small"
    chat_model: str = "gpt-4o"
    vector_dimensions: int = 1536
    cache_ttl_seconds: int = 3600

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
