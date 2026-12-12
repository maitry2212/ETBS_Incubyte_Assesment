import pytest
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone
from app.models.user import User, UserRole
from app.models.event import Event, EventCategory
from app.models.booking import Booking, BookingStatus

def test_create_and_read_user(db_session):
    user = User(
        name="Test User",
        email="test@example.com",
        password_hash="hashed_password",
        role=UserRole.USER
    )
    db_session.add(user)
    db_session.commit()

    saved = db_session.query(User).filter_by(email="test@example.com").first()
    assert saved is not None
    assert saved.name == "Test User"
    assert saved.role == UserRole.USER

def test_event_code_unique_constraint(db_session):
    event1 = Event(
        code="EVT001",
        name="Concert",
        venue="Arena",
        category=EventCategory.CONCERT,
        date_time=datetime.now(timezone.utc),
        price_minor=1000,
        seats_available=100
    )
    db_session.add(event1)
    db_session.commit()

    event2 = Event(
        code="EVT001",
        name="Duplicate",
        venue="Stadium",
        category=EventCategory.CONCERT,
        date_time=datetime.now(timezone.utc),
        price_minor=2000,
        seats_available=50
    )
    db_session.add(event2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

def test_event_negative_seats_constraint(db_session):
    event = Event(
        code="EVT002",
        name="Negative Seats",
        venue="Hall",
        category=EventCategory.THEATRE,
        date_time=datetime.now(timezone.utc),
        price_minor=500,
        seats_available=-5
    )
    db_session.add(event)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
