from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    project_name: str = "Data Governance & Quality Suite API"
    api_prefix: str = "/api/v1"
    environment: str = "dev"
    database_url: str = "postgresql+psycopg2://governance:governance@localhost:5432/governance"
    basic_auth_username: str = "admin"
    basic_auth_password: str = "change-me"
    default_page_size: int = 50
    cors_allow_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="DGQS_", extra="ignore")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
