import re
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

from app.models.booking import Booking, BookingStatus
from app.models.event import Event, EventCategory
from app.models.user import UserRole

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def as_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def to_minor(price: float) -> int:
    return int(round(price * 100))


def to_major(price_minor: int) -> float:
    return round(price_minor / 100, 2)


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class RegisterIn(CamelModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Name is required")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not EMAIL_RE.match(cleaned):
            raise ValueError("Invalid email address")
        return cleaned


class LoginIn(CamelModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class UserOut(CamelModel):
    id: int
    name: str
    email: str
    role: UserRole
    created_at: datetime


class AuthOut(CamelModel):
    token: str
    user: UserOut


class EventBase(CamelModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    venue: str = Field(min_length=1, max_length=200)
    category: EventCategory
    date_time: datetime
    price: float = Field(ge=0)

    @field_validator("code", "name", "venue")
    @classmethod
    def non_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned

    @field_validator("date_time")
    @classmethod
    def normalize_dt(cls, v: datetime) -> datetime:
        return as_utc(v)


class EventCreate(EventBase):
    seats_available: int = Field(ge=0, strict=True)


class EventUpdate(EventBase):
    pass


class AddSeatsIn(CamelModel):
    seats: int = Field(ge=1, strict=True)


class EventOut(CamelModel):
    id: int
    code: str
    name: str
    venue: str
    category: EventCategory
    date_time: datetime
    price: float
    seats_available: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_event(cls, event: Event) -> "EventOut":
        return cls(
            id=event.id,
            code=event.code,
            name=event.name,
            venue=event.venue,
            category=event.category,
            date_time=as_utc(event.date_time),
            price=to_major(event.price_minor),
            seats_available=event.seats_available,
            created_at=as_utc(event.created_at),
            updated_at=as_utc(event.updated_at),
        )


class BookIn(CamelModel):
    tickets: int = Field(ge=1, strict=True)


class BookingOut(CamelModel):
    id: int
    user_id: int
    event_id: int
    event_name: str
    venue: str
    date_time: datetime
    tickets: int
    total_price: float
    booked_at: datetime
    status: BookingStatus
    can_cancel: bool

    @classmethod
    def from_booking(cls, booking: Booking, now: datetime | None = None) -> "BookingOut":
        current = now or datetime.now(timezone.utc)
        event_dt = as_utc(booking.event.date_time)
        return cls(
            id=booking.id,
            user_id=booking.user_id,
            event_id=booking.event_id,
            event_name=booking.event.name,
            venue=booking.event.venue,
            date_time=event_dt,
            tickets=booking.tickets,
            total_price=to_major(booking.total_price_minor),
            booked_at=as_utc(booking.booked_at),
            status=booking.status,
            can_cancel=(booking.status == BookingStatus.CONFIRMED and event_dt > current),
        )
