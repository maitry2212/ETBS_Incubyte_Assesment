from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.security import api_error, get_current_user, require_admin
from app.database import get_db
from app.models.booking import Booking, BookingStatus
from app.models.event import Event, EventCategory
from app.models.user import User
from app.schemas import (
    AddSeatsIn,
    BookIn,
    BookingOut,
    EventCreate,
    EventOut,
    EventUpdate,
    as_utc,
    to_minor,
)

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=list[EventOut])
def list_upcoming_events(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    events = (
        db.query(Event)
        .filter(Event.date_time > now)
        .order_by(Event.date_time.asc())
        .all()
    )
    return [EventOut.from_event(e) for e in events]


# Registered before /{event_id} so "search" is never parsed as an integer ID
@router.get("/search", response_model=list[EventOut])
def search_events(
    q: str | None = None,
    venue: str | None = None,
    category: EventCategory | None = None,
    date_from: datetime | None = Query(default=None, alias="dateFrom"),
    date_to: datetime | None = Query(default=None, alias="dateTo"),
    min_price: float | None = Query(default=None, alias="minPrice", ge=0),
    max_price: float | None = Query(default=None, alias="maxPrice", ge=0),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise api_error(status.HTTP_400_BAD_REQUEST, "VALIDATION_ERROR", "minPrice cannot exceed maxPrice")
    if date_from is not None and date_to is not None and as_utc(date_from) > as_utc(date_to):
        raise api_error(status.HTTP_400_BAD_REQUEST, "VALIDATION_ERROR", "dateFrom cannot be after dateTo")

    now = datetime.now(timezone.utc)
    query = db.query(Event).filter(Event.date_time > now)

    if q and q.strip():
        query = query.filter(Event.name.ilike(f"%{q.strip()}%"))
    if venue and venue.strip():
        query = query.filter(Event.venue.ilike(f"%{venue.strip()}%"))
    if category is not None:
        query = query.filter(Event.category == category)
    if date_from is not None:
        query = query.filter(Event.date_time >= as_utc(date_from))
    if date_to is not None:
        query = query.filter(Event.date_time <= as_utc(date_to))
    if min_price is not None:
        query = query.filter(Event.price_minor >= to_minor(min_price))
    if max_price is not None:
        query = query.filter(Event.price_minor <= to_minor(max_price))

    events = query.order_by(Event.date_time.asc()).all()
    return [EventOut.from_event(e) for e in events]


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if db.query(Event).filter(Event.code == payload.code).first():
        raise api_error(status.HTTP_409_CONFLICT, "EVENT_CODE_EXISTS", "Event code already exists")

    event = Event(
        code=payload.code,
        name=payload.name,
        venue=payload.venue,
        category=payload.category,
        date_time=payload.date_time,
        price_minor=to_minor(payload.price),
        seats_available=payload.seats_available,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return EventOut.from_event(event)


@router.put("/{event_id}", response_model=EventOut)
def update_event(
    event_id: int,
    payload: EventUpdate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise api_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Event not found")

    duplicate = db.query(Event).filter(Event.code == payload.code, Event.id != event_id).first()
    if duplicate:
        raise api_error(status.HTTP_409_CONFLICT, "EVENT_CODE_EXISTS", "Event code already exists")

    # Seats are changed only through book, cancel, and add-seats
    event.code = payload.code
    event.name = payload.name
    event.venue = payload.venue
    event.category = payload.category
    event.date_time = payload.date_time
    event.price_minor = to_minor(payload.price)
    db.commit()
    db.refresh(event)
    return EventOut.from_event(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise api_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Event not found")

    has_confirmed = (
        db.query(Booking)
        .filter(Booking.event_id == event_id, Booking.status == BookingStatus.CONFIRMED)
        .first()
    )
    if has_confirmed:
        raise api_error(
            status.HTTP_409_CONFLICT,
            "EVENT_HAS_BOOKINGS",
            "Cannot delete event with confirmed bookings",
        )

    db.delete(event)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{event_id}/add-seats", response_model=EventOut)
def add_seats(
    event_id: int,
    payload: AddSeatsIn,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    res = db.execute(
        update(Event)
        .where(Event.id == event_id)
        .values(seats_available=Event.seats_available + payload.seats)
    )
    if res.rowcount == 0:
        db.rollback()
        raise api_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Event not found")

    db.commit()
    event = db.query(Event).filter(Event.id == event_id).first()
    return EventOut.from_event(event)


@router.post("/{event_id}/book", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def book_tickets(
    event_id: int,
    payload: BookIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise api_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Event not found")

    now = datetime.now(timezone.utc)
    if as_utc(event.date_time) <= now:
        raise api_error(status.HTTP_409_CONFLICT, "EVENT_STARTED", "Cannot book an event that has already started")

    # Conditional atomic update prevents overselling under concurrent requests
    res = db.execute(
        update(Event)
        .where(Event.id == event_id, Event.seats_available >= payload.tickets)
        .values(seats_available=Event.seats_available - payload.tickets)
    )
    if res.rowcount == 0:
        db.rollback()
        raise api_error(status.HTTP_409_CONFLICT, "NOT_ENOUGH_SEATS", "Not enough seats available")

    booking = Booking(
        user_id=current_user.id,
        event_id=event.id,
        tickets=payload.tickets,
        total_price_minor=event.price_minor * payload.tickets,
        status=BookingStatus.CONFIRMED,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return BookingOut.from_booking(booking, now)
