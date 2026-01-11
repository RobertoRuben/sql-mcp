from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="ignore"
    )

    mcp_app_name: str = "sql-mcp"
    mcp_app_version: str = "0.1.0"
    mcp_app_port: int = 3030
    mcp_env: str = "development"

    database_host: str = "localhost"
    database_port: int = 5432
    database_user: str
    database_password: str
    database_name: str

@lru_cache
def get_settings():
    return Settings()