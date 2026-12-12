from datetime import datetime, timezone
from app.models.user import User, UserRole
from app.models.event import Event, EventCategory
from app.models.booking import Booking, BookingStatus

def make_user(db_session, name="Test User", email="user@example.com", password_hash="hashed", role=UserRole.USER):
    user = User(name=name, email=email, password_hash=password_hash, role=role)
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user

def make_event(db_session, code="EVT001", name="Concert", venue="Arena", category=EventCategory.CONCERT, date_time=None, price_minor=1000, seats_available=100):
    if date_time is None:
        date_time = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)
    event = Event(
        code=code,
        name=name,
        venue=venue,
        category=category,
        date_time=date_time,
        price_minor=price_minor,
        seats_available=seats_available
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)
    return event
