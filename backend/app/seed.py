from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.core.security import hash_password
from app.database import SessionLocal, init_db
from app.models.event import Event, EventCategory
from app.models.user import User, UserRole


def seed_data() -> None:
    init_db()
    with SessionLocal() as db:
        admin = db.query(User).filter(User.email == settings.admin_email.lower()).first()
        if not admin:
            db.add(
                User(
                    name=settings.admin_name,
                    email=settings.admin_email.lower(),
                    password_hash=hash_password(settings.admin_password),
                    role=UserRole.ADMIN,
                )
            )

        if db.query(Event).count() == 0:
            now = datetime.now(timezone.utc)
            samples = [
                Event(
                    code="CONF-2027-01",
                    name="Cloud & AI Summit",
                    venue="Bengaluru Convention Centre",
                    category=EventCategory.CONFERENCE,
                    date_time=now + timedelta(days=7),
                    price_minor=149900,
                    seats_available=80,
                ),
                Event(
                    code="CONC-2027-02",
                    name="Indie Nights Live",
                    venue="Mumbai Amphitheatre",
                    category=EventCategory.CONCERT,
                    date_time=now + timedelta(days=14),
                    price_minor=79900,
                    seats_available=150,
                ),
                Event(
                    code="SPRT-2027-03",
                    name="City Premier Football Final",
                    venue="Hyderabad Stadium",
                    category=EventCategory.SPORTS,
                    date_time=now + timedelta(days=21),
                    price_minor=49900,
                    seats_available=200,
                ),
            ]
            db.add_all(samples)

        db.commit()


if __name__ == "__main__":
    seed_data()
    print("Seed completed successfully.")
