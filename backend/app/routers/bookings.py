from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy import update
from sqlalchemy.orm import Session, joinedload

from app.core.security import api_error, get_current_user
from app.database import get_db
from app.models.booking import Booking, BookingStatus
from app.models.event import Event
from app.models.user import User
from app.schemas import BookingOut, as_utc

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.get("/me", response_model=list[BookingOut])
def my_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    bookings = (
        db.query(Booking)
        .options(joinedload(Booking.event))
        .filter(Booking.user_id == current_user.id)
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
        .all()
    )
    return [BookingOut.from_booking(b, now) for b in bookings]


@router.post("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    booking = (
        db.query(Booking)
        .options(joinedload(Booking.event))
        .filter(Booking.id == booking_id)
        .first()
    )
    if not booking:
        raise api_error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Booking not found")

    if booking.user_id != current_user.id:
        raise api_error(status.HTTP_403_FORBIDDEN, "FORBIDDEN", "You can only cancel your own bookings")

    if booking.status == BookingStatus.CANCELLED:
        raise api_error(status.HTTP_409_CONFLICT, "ALREADY_CANCELLED", "Booking is already cancelled")

    now = datetime.now(timezone.utc)
    if as_utc(booking.event.date_time) <= now:
        raise api_error(status.HTTP_409_CONFLICT, "EVENT_STARTED", "Cannot cancel after the event has started")

    # Conditional status flip guarantees seats are restored at most once
    res = db.execute(
        update(Booking)
        .where(Booking.id == booking_id, Booking.status == BookingStatus.CONFIRMED)
        .values(status=BookingStatus.CANCELLED)
    )
    if res.rowcount == 0:
        db.rollback()
        raise api_error(status.HTTP_409_CONFLICT, "ALREADY_CANCELLED", "Booking is already cancelled")

    db.execute(
        update(Event)
        .where(Event.id == booking.event_id)
        .values(seats_available=Event.seats_available + booking.tickets)
    )
    db.commit()
    db.expire(booking)
    refreshed = (
        db.query(Booking)
        .options(joinedload(Booking.event))
        .filter(Booking.id == booking_id)
        .first()
    )
    return BookingOut.from_booking(refreshed, now)
