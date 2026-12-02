"""Booking rules: time slots, opening hours and capacity checks."""

from config import DAY_HALVES, SLOT_BY_LABEL, TIME_SLOTS
from extensions import db
from models import Booking


def resolve_time_slot(value):
    """Turn "morning" or its label "09:00-13:00" into the slot key.
    Returns None if the value is not a known slot."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if value in TIME_SLOTS:
        return value
    return SLOT_BY_LABEL.get(value)


def slot_label(slot):
    return TIME_SLOTS[slot][1]


def halves_of(slot):
    return TIME_SLOTS[slot][0]


def centre_open_during(centre, slot):
    """True if the centre is open for at least part of every half-day the
    slot covers (e.g. a centre open 10:00-16:00 can take a morning booking)."""
    for half in halves_of(slot):
        start, end = DAY_HALVES[half]
        if not (centre.opens_at < end and centre.closes_at > start):
            return False
    return True


def check_centre_can_take(
    centre, booking_date, time_slot, spaces, exclude_booking_id=None
):
    """Return (error_body, status_code) if the centre cannot take the booking,
    or None if it can. Used by POST /bookings, PATCH /bookings and, in Sprint 2,
    manual reassignment.

    Capacity is checked per half-day: an all_day booking uses a space in both
    the morning and the afternoon, so it is counted in both."""
    if centre.status != "open":
        return {"error": "Cooling centre is currently closed"}, 409

    if not centre_open_during(centre, time_slot):
        return {
            "error": "Cooling centre is not open during this time slot",
            "opening_hours": centre.opening_hours,
        }, 409

    # Spaces already booked per slot at this centre on this date.
    query = (
        db.select(Booking.time_slot, db.func.sum(Booking.spaces_required))
        .where(
            Booking.centre_id == centre.centre_id,
            Booking.booking_date == booking_date,
            Booking.status == "Confirmed",
        )
        .group_by(Booking.time_slot)
    )
    if exclude_booking_id is not None:
        query = query.where(Booking.booking_id != exclude_booking_id)
    booked_by_slot = dict(db.session.execute(query).all())

    # Free spaces in each half the new booking needs; it must fit in all.
    free_spaces = []
    for half in halves_of(time_slot):
        used = sum(
            spaces_booked
            for slot, spaces_booked in booked_by_slot.items()
            if half in halves_of(slot)
        )
        free_spaces.append(centre.capacity - used)

    available = min(free_spaces)
    if spaces > available:
        return {
            "error": "Not enough capacity available",
            "available_spaces": max(0, available),
        }, 409
    return None
