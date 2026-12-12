import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.core.config import settings

if settings.test_database_url and settings.database_url and settings.test_database_url == settings.database_url:
    raise RuntimeError("TEST_DATABASE_URL must not equal DATABASE_URL!")

test_engine = create_engine(settings.test_database_url, echo=False)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

@pytest.fixture(scope="function", autouse=True)
def db_session():
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)
