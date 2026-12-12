import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal, engine, get_db, init_db
from app.models.booking import Booking, BookingStatus
from app.models.event import Event, EventCategory
from app.models.user import User, UserRole


def _uid() -> str:
    return uuid.uuid4().hex[:10]


@pytest.fixture(scope="module", autouse=True)
def ensure_neon_schema():
    """Ensure tables exist in Neon DB before running Neon CRUD tests."""
    init_db()


def test_neon_connection_and_schema():
    assert engine.dialect.name == "postgresql"

    db_gen = get_db()
    session = next(db_gen)
    try:
        assert session.execute(text("SELECT 1")).scalar() == 1
        assert session.execute(text("SELECT current_database()")).scalar() == "neondb"
        tables = set(inspect(session.bind).get_table_names())
        assert {"users", "events", "bookings"}.issubset(tables)
    finally:
        db_gen.close()


def test_neon_user_crud():
    email = f"crud_user_{_uid()}@example.com"
    created_id = None

    try:
        # Create
        with SessionLocal() as db:
            user = User(
                name="Neon User",
                email=email,
                password_hash="hashed_pw",
                role=UserRole.USER,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            created_id = user.id
            assert created_id is not None
            assert user.created_at is not None

        # Read
        with SessionLocal() as db:
            fetched = db.query(User).filter(User.id == created_id).first()
            assert fetched is not None
            assert fetched.email == email
            assert fetched.name == "Neon User"
            assert fetched.role == UserRole.USER

            # Duplicate email constraint check
            dup = User(
                name="Dup User",
                email=email,
                password_hash="hashed_pw",
                role=UserRole.USER,
            )
            db.add(dup)
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

        # Update
        with SessionLocal() as db:
            to_update = db.query(User).filter(User.id == created_id).first()
            to_update.name = "Neon Admin"
            to_update.role = UserRole.ADMIN
            db.commit()

        with SessionLocal() as db:
            updated = db.query(User).filter(User.id == created_id).first()
            assert updated is not None
            assert updated.name == "Neon Admin"
            assert updated.role == UserRole.ADMIN

        # Delete
        with SessionLocal() as db:
            to_delete = db.query(User).filter(User.id == created_id).first()
            db.delete(to_delete)
            db.commit()
            created_id = None

        with SessionLocal() as db:
            assert db.query(User).filter(User.email == email).first() is None
    finally:
        if created_id is not None:
            with SessionLocal() as db:
                leftover = db.query(User).filter(User.id == created_id).first()
                if leftover:
                    db.delete(leftover)
                    db.commit()


def test_neon_event_crud():
    code = f"NEON-{_uid()}"
    created_id = None

    try:
        # Create
        with SessionLocal() as db:
            event = Event(
                code=code,
                name="Neon Launch Concert",
                venue="Main Arena",
                category=EventCategory.CONCERT,
                date_time=datetime(2030, 6, 15, 19, 30, tzinfo=timezone.utc),
                price_minor=2500,
                seats_available=120,
            )
            db.add(event)
            db.commit()
            db.refresh(event)
            created_id = event.id
            assert created_id is not None

        # Read
        with SessionLocal() as db:
            fetched = db.query(Event).filter(Event.id == created_id).first()
            assert fetched is not None
            assert fetched.code == code
            assert fetched.category == EventCategory.CONCERT
            assert fetched.seats_available == 120

            # Negative seats check constraint
            bad_event = Event(
                code=f"BAD-{_uid()}",
                name="Invalid Event",
                venue="Nowhere",
                category=EventCategory.THEATRE,
                date_time=datetime(2030, 6, 15, 19, 30, tzinfo=timezone.utc),
                price_minor=500,
                seats_available=-1,
            )
            db.add(bad_event)
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

        # Update
        with SessionLocal() as db:
            to_update = db.query(Event).filter(Event.id == created_id).first()
            to_update.venue = "Grand Stadium"
            to_update.price_minor = 3000
            to_update.seats_available = 95
            db.commit()

        with SessionLocal() as db:
            updated = db.query(Event).filter(Event.id == created_id).first()
            assert updated is not None
            assert updated.venue == "Grand Stadium"
            assert updated.price_minor == 3000
            assert updated.seats_available == 95

        # Delete
        with SessionLocal() as db:
            to_delete = db.query(Event).filter(Event.id == created_id).first()
            db.delete(to_delete)
            db.commit()
            created_id = None

        with SessionLocal() as db:
            assert db.query(Event).filter(Event.code == code).first() is None
    finally:
        if created_id is not None:
            with SessionLocal() as db:
                leftover = db.query(Event).filter(Event.id == created_id).first()
                if leftover:
                    db.delete(leftover)
                    db.commit()


def test_neon_booking_crud_and_cascade():
    uid = _uid()
    user_id = None
    event_id = None
    booking_id = None

    try:
        # Setup parent User and Event + Create Booking
        with SessionLocal() as db:
            user = User(
                name="Booking User",
                email=f"booker_{uid}@example.com",
                password_hash="hashed",
                role=UserRole.USER,
            )
            event = Event(
                code=f"BK-{uid}",
                name="Tech Conf",
                venue="Expo Center",
                category=EventCategory.CONFERENCE,
                date_time=datetime(2030, 9, 1, 10, 0, tzinfo=timezone.utc),
                price_minor=1500,
                seats_available=50,
            )
            db.add_all([user, event])
            db.commit()
            db.refresh(user)
            db.refresh(event)
            user_id = user.id
            event_id = event.id

            booking = Booking(
                user_id=user_id,
                event_id=event_id,
                tickets=2,
                total_price_minor=3000,
                status=BookingStatus.CONFIRMED,
            )
            db.add(booking)
            db.commit()
            db.refresh(booking)
            booking_id = booking.id
            assert booking_id is not None

        # Read & verify relationships + check constraint
        with SessionLocal() as db:
            fetched = db.query(Booking).filter(Booking.id == booking_id).first()
            assert fetched is not None
            assert fetched.tickets == 2
            assert fetched.total_price_minor == 3000
            assert fetched.status == BookingStatus.CONFIRMED
            assert fetched.user.id == user_id
            assert fetched.event.id == event_id

            bad_booking = Booking(
                user_id=user_id,
                event_id=event_id,
                tickets=0,
                total_price_minor=0,
                status=BookingStatus.CONFIRMED,
            )
            db.add(bad_booking)
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

        # Update
        with SessionLocal() as db:
            to_update = db.query(Booking).filter(Booking.id == booking_id).first()
            to_update.tickets = 3
            to_update.total_price_minor = 4500
            to_update.status = BookingStatus.CANCELLED
            db.commit()

        with SessionLocal() as db:
            updated = db.query(Booking).filter(Booking.id == booking_id).first()
            assert updated is not None
            assert updated.tickets == 3
            assert updated.total_price_minor == 4500
            assert updated.status == BookingStatus.CANCELLED

        # Delete booking directly
        with SessionLocal() as db:
            to_delete = db.query(Booking).filter(Booking.id == booking_id).first()
            db.delete(to_delete)
            db.commit()
            booking_id = None

        with SessionLocal() as db:
            assert db.query(Booking).filter(Booking.user_id == user_id).first() is None
    finally:
        with SessionLocal() as db:
            if booking_id is not None:
                b = db.query(Booking).filter(Booking.id == booking_id).first()
                if b:
                    db.delete(b)
            if event_id is not None:
                e = db.query(Event).filter(Event.id == event_id).first()
                if e:
                    db.delete(e)
            if user_id is not None:
                u = db.query(User).filter(User.id == user_id).first()
                if u:
                    db.delete(u)
            db.commit()
