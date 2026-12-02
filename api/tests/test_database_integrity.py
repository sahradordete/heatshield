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


# --- CHECK constraints -------------------------------------------------------
# Each case: (model, bad field values, constraint that should reject it).
# The API already validates these; here we write straight to the database to
# show it refuses bad data even if a controller check is missed.

from datetime import time  # noqa: E402

from models import CoolingCentre  # noqa: E402


def valid_request(**overrides):
    fields = dict(description="d", category="Welfare", area="Bolton",
                  priority="medium", status="new")
    fields.update(overrides)
    return SupportRequest(**fields)


def valid_centre(**overrides):
    fields = dict(name="Test Hall", area="Bolton", capacity=2,
                  opens_at=time(9), closes_at=time(17), status="open")
    fields.update(overrides)
    return CoolingCentre(**fields)


BAD_ROWS = [
    ("request", {"category": "Nonsense"}, "ck_request_category"),
    ("request", {"priority": "urgent"}, "ck_request_priority"),
    ("request", {"status": "done"}, "ck_request_status"),
    ("request", {"description": "   "}, "ck_request_description_not_blank"),
    ("request", {"area": ""}, "ck_request_area_not_blank"),
    ("centre", {"capacity": 0}, "ck_centre_capacity_positive"),
    ("centre", {"capacity": -5}, "ck_centre_capacity_positive"),
    ("centre", {"status": "maybe"}, "ck_centre_status"),
    ("centre", {"name": " "}, "ck_centre_name_not_blank"),
    ("centre", {"area": ""}, "ck_centre_area_not_blank"),
    ("booking", {"spaces_required": 0}, "ck_booking_spaces_positive"),
    ("booking", {"status": "Pending"}, "ck_booking_status"),
    ("booking", {"booking_time": "  "}, "ck_booking_time_not_blank"),
]


@pytest.mark.parametrize("kind, bad, constraint", BAD_ROWS,
                         ids=[case[2] + "-" + str(list(case[1].values())[0]) for case in BAD_ROWS])
def test_check_constraint_rejects_bad_value(seeded_client, kind, bad, constraint):
    if kind == "request":
        row = valid_request(**bad)
    elif kind == "centre":
        row = valid_centre(**bad)
    else:
        row = booking_row(request_id=make_request(), **bad)

    db.session.add(row)
    with pytest.raises(IntegrityError) as error:
        db.session.commit()
    db.session.rollback()
    assert constraint in str(error.value)


def test_valid_rows_pass_every_check(seeded_client):
    db.session.add_all([valid_request(), valid_centre()])
    db.session.commit()
    db.session.add(booking_row(request_id=make_request(), spaces_required=2))
    db.session.commit()
