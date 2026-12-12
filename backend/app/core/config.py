import os
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(ENV_PATH)


class Settings(BaseSettings):
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///etbs.db")
    jwt_secret: str = os.getenv("JWT_SECRET", "dev-secret-key-change-in-production-32bytes")
    jwt_expires_minutes: int = int(os.getenv("JWT_EXPIRES_MINUTES", "120"))
    cors_origins: str = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
    admin_name: str = os.getenv("ADMIN_NAME", "Admin User")
    admin_email: str = os.getenv("ADMIN_EMAIL", "admin@etbs.com")
    admin_password: str = os.getenv("ADMIN_PASSWORD", "Admin123!")

    class Config:
        env_file = str(ENV_PATH)
        extra = "ignore"


settings = Settings()
