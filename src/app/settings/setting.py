from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration settings derived from environment variables.

    This class handles the loading and validation of configuration parameters
    from a `.env` file or system environment variables. It defines strict types
    for database credentials and MCP server settings.

    Attributes:
        database_user (str): The username for the SQL Server connection.
        database_password (str): The password for the SQL Server connection.
        database_name (str): The target database name.
        database_host (str): The database server hostname or IP address.
        database_port (int): The database port. Defaults to 1433.
        mcp_app_name (str): The name of the MCP application. Defaults to "SQL Explorer".
        mcp_app_version (str): The version of the application. Defaults to "0.1.0".
        mcp_app_port (int): The port the MCP server will listen on. Defaults to 3030.
        mcp_env (str): The current environment (e.g., "development", "production").
            Defaults to "development".
    """

    database_user: str
    database_password: str
    database_name: str
    database_host: str
    database_port: int = 1433

    mcp_app_name: str = "SQL Explorer"
    mcp_app_version: str = "0.1.0"
    mcp_app_port: int = 3030
    mcp_env: str = "development"

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


@lru_cache
def get_settings() -> Settings:
    """Retrieves a cached instance of the application settings.

    This function ensures that the settings are loaded and validated from the
    environment files only once to improve performance and maintain consistency
    throughout the application lifecycle.

    Returns:
        Settings: The initialized application configuration object.
    """
    return Settings()
