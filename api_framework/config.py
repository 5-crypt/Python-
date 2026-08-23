"""Environment-driven test configuration."""

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    base_url: str = os.getenv("API_BASE_URL", "http://127.0.0.1:0")
    timeout: float = float(os.getenv("API_TIMEOUT", "5"))
    log_level: str = os.getenv("API_LOG_LEVEL", "INFO")


settings = Settings()

