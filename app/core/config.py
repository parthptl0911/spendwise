"""
app/core/config.py

Application configuration module for SpendWise.
Loads all settings from environment variables or .env file using pydantic-settings.
Also configures Loguru structured logging.
"""
import sys
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables or spendwise.env file.

    All secrets (SECRET_KEY, DATABASE_URL) are read from environment only.
    Never hardcoded in source code.
    """

    model_config = SettingsConfigDict(
        env_file="spendwise.env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./spendwise.db"

    # Security
    SECRET_KEY: str = "change-this-secret-key-in-production"

    # Token expiry
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Application
    APP_NAME: str = "SpendWise"
    DEBUG: bool = False


def configure_logging() -> None:
    """
    Configure Loguru for structured logging.

    Sets up:
    - File sink: logs/application.log with rotation, retention, and compression
    - Stdout sink: colored console output for development

    Must be called once at application startup from main.py.
    """
    from loguru import logger

    # Remove default Loguru handler
    logger.remove()

    # Ensure logs directory exists
    Path("logs").mkdir(exist_ok=True)

    # File sink: structured logs with rotation
    logger.add(
        "logs/application.log",
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        level="INFO",
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level:<8} | {extra[request_id]:<36} | {message}",
        enqueue=True,  # Thread-safe async logging
        backtrace=True,
        diagnose=False,  # Never expose variable values in production tracebacks
    )

    # Stdout sink: colored output for local development
    logger.add(
        sys.stdout,
        level="INFO",
        format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | {message}",
        colorize=True,
    )


# Module-level singleton — import this everywhere
settings = Settings()
