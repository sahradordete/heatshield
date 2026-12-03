"""Database-level rules, tested by bypassing the API and writing models
directly. These prove the database itself protects the data, not just the
validation in the controllers. One example of each kind of rule is enough:
the other rules of the same kind are built the same way."""

from datetime import date, time

import pytest
from sqlalchemy.exc import IntegrityError

from app import db
from models import Booking, CoolingCentre, SupportRequest


def make_request():
    record = SupportRequest(description="d", category="Welfare", area_id=1)
    db.session.add(record)
    db.session.commit()
    return record.request_id


def booking_row(**overrides):
    row = dict(request_id=1, centre_id=1, booking_date=date(2026, 12, 1),
               time_slot="morning", spaces_required=1, status="Confirmed")
    row.update(overrides)
    return Booking(**row)


def centre_row(**overrides):
    row = dict(name="Test Hall", area_id=1, capacity=2,
               opens_at=time(9), closes_at=time(17), status="open")
    row.update(overrides)
    return CoolingCentre(**row)


def test_foreign_keys_are_enforced(seeded_client):
    """SQLite ignores foreign keys unless they are switched on."""
    db.session.add(booking_row(request_id=make_request(), centre_id=999))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


BAD_ROWS = [
    # (bad row, constraint that should reject it)
    (lambda: SupportRequest(description="d", category="Nonsense", area_id=1),
     "ck_request_category"),                       # value from a fixed list
    (lambda: centre_row(capacity=0), "ck_centre_capacity_positive"),       # range
    (lambda: centre_row(opens_at=time(17), closes_at=time(9)),
     "ck_centre_closes_after_opens"),              # comparing two columns
    (lambda: booking_row(request_id=make_request(), time_slot="evening"),
     "ck_booking_time_slot"),                      # fixed booking slots
]


@pytest.mark.parametrize("make_row, constraint", BAD_ROWS,
                         ids=[constraint for _, constraint in BAD_ROWS])
def test_check_constraint_rejects_bad_value(seeded_client, make_row, constraint):
    db.session.add(make_row())
    with pytest.raises(IntegrityError) as error:
        db.session.commit()
    db.session.rollback()
    assert constraint in str(error.value)
