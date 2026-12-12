from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/etbs"
    test_database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/etbs_test"
    jwt_secret: str = "secret"
    jwt_expires_minutes: int = 60
    cors_origins: str = "http://localhost:5173"

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
