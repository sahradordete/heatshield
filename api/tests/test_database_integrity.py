"""Database-level rules, tested by bypassing the API and writing models
directly. These prove the database itself protects the data, not just the
validation in the controllers."""

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import db
from models import Booking, SupportRequest


def make_request():
    record = SupportRequest(description="d", category="Welfare", area="Bolton")
    db.session.add(record)
    db.session.commit()
    return record.request_id


def booking_row(**overrides):
    row = dict(request_id=1, centre_id=1, booking_date=date(2026, 12, 1),
               booking_time="am", spaces_required=1, status="Confirmed")
    row.update(overrides)
    return Booking(**row)


def test_foreign_keys_are_switched_on(client):
    assert db.session.execute(text("PRAGMA foreign_keys")).scalar() == 1


def test_booking_with_unknown_centre_is_rejected(seeded_client):
    db.session.add(booking_row(request_id=make_request(), centre_id=999))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_booking_with_unknown_request_is_rejected(seeded_client):
    db.session.add(booking_row(request_id=999, centre_id=1))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_request_with_bookings_cannot_be_deleted(seeded_client):
    rid = make_request()
    db.session.add(booking_row(request_id=rid))
    db.session.commit()
    # Raw SQL so the ORM doesn't try to null out the booking's request_id first.
    with pytest.raises(IntegrityError):
        db.session.execute(text("DELETE FROM support_request WHERE request_id = :id"),
                           {"id": rid})
        db.session.commit()
    db.session.rollback()
