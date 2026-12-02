"""Booking rules: centre open/closed and capacity checks."""

from extensions import db
from models import Booking


def check_centre_can_take(
    centre, booking_date, booking_time, spaces, exclude_booking_id=None
):
    """Return (error_body, status_code) if the centre cannot take the booking,
    or None if it can. Used by POST /bookings, PATCH /bookings and, in Sprint 2,
    manual reassignment."""
    if centre.status != "open":
        return {"error": "Cooling centre is currently closed"}, 409

    query = db.select(db.func.coalesce(db.func.sum(Booking.spaces_required), 0)).where(
        Booking.centre_id == centre.centre_id,
        Booking.booking_date == booking_date,
        Booking.booking_time == booking_time,
        Booking.status == "Confirmed",
    )
    if exclude_booking_id is not None:
        query = query.where(Booking.booking_id != exclude_booking_id)
    booked_spaces = db.session.scalar(query)

    if booked_spaces + spaces > centre.capacity:
        return {
            "error": "Not enough capacity available",
            "available_spaces": max(0, centre.capacity - booked_spaces),
        }, 409
    return None
