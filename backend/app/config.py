"""AppCassa config from env."""
import os
from functools import lru_cache


class Settings:
    MONGO_URL: str = os.getenv("MONGO_URL", "")
    DB_NAME: str = os.getenv("DB_NAME", "Gestionale")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24 * 7
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "")
    ADMIN_PASSWORD_HASH: str = os.getenv("ADMIN_PASSWORD_HASH", "")
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "/var/data/appcassa")
    MAX_UPLOAD_MB: int = 10
    CORS_ORIGINS: list = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,https://appcassa.onrender.com",
    ).split(",")


@lru_cache
def get_settings() -> Settings:
    return Settings()
