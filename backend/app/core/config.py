from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "sqlite:///etbs.db"
    test_database_url: str = "sqlite+pysqlite:///:memory:"
    jwt_secret: str = "secret"
    jwt_expires_minutes: int = 60
    cors_origins: str = "http://localhost:5173"

    class Config:
        env_file = None
        extra = "ignore"

settings = Settings()
