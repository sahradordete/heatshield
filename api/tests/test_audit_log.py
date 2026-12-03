"""Audit log: every create/change to a support request or booking is recorded
in the same transaction, and audit records can never be edited or deleted."""

import pytest

from app import db
from models import AuditLog

VALID = {"description": "Needs a cool place", "category": "Cooling Space", "area": "Bolton"}


def make_request(client, **overrides):
    return client.post("/api/requests", json={**VALID, **overrides}).get_json()["request_id"]


def book(client, request_id, slot="morning", centre_id=2, spaces=1):
    return client.post("/api/bookings", json={
        "request_id": request_id, "centre_id": centre_id,
        "booking_date": "2026-12-01", "time_slot": slot, "spaces_required": spaces})


def audit(client, **filters):
    r = client.get("/api/audit", query_string=filters)
    assert r.status_code == 200
    return r.get_json()


# --- support requests ---------------------------------------------------------

def test_update_records_only_changed_fields_with_old_and_new(client):
    rid = make_request(client)
    client.patch(f"/api/requests/{rid}", json={"status": "in_progress", "area": "Bolton"})
    entries = audit(client, entity_type="support_request", entity_id=rid, action="update")
    assert len(entries) == 1
    # area was sent but did not change, so it is not recorded
    assert entries[0]["changes"] == {"status": {"old": "new", "new": "in_progress"}}


def test_rejected_update_changes_nothing_and_adds_no_record(client):
    rid = make_request(client)
    r = client.patch(f"/api/requests/{rid}", json={"area": "Horwich", "priority": "urgent"})
    assert r.status_code == 400
    assert client.get(f"/api/requests/{rid}").get_json()["area"] == "Bolton"
    assert audit(client, entity_id=rid, action="update") == []


# --- bookings -----------------------------------------------------------------

def test_cancel_and_confirm_are_audited(seeded_client):
    bid = book(seeded_client, make_request(seeded_client)).get_json()["booking_id"]
    seeded_client.patch(f"/api/bookings/{bid}", json={"status": "Cancelled"})
    seeded_client.patch(f"/api/bookings/{bid}", json={"status": "Confirmed"})
    entries = audit(seeded_client, entity_type="booking", entity_id=bid)
    # newest first
    assert [e["action"] for e in entries] == ["confirm", "cancel", "create"]
    assert entries[1]["changes"] == {"status": {"old": "Confirmed", "new": "Cancelled"}}


def test_rejected_booking_adds_no_record(seeded_client):
    rid = make_request(seeded_client)
    assert book(seeded_client, rid, spaces=99).status_code == 409  # over capacity
    assert audit(seeded_client, entity_type="booking") == []


# --- the endpoint -------------------------------------------------------------

# --- database level ---------------------------------------------------------

def test_audit_records_cannot_be_edited_or_deleted(client):
    make_request(client)
    entry = db.session.scalars(db.select(AuditLog)).first()

    entry.actor = "someone else"
    with pytest.raises(ValueError, match="cannot be changed"):
        db.session.commit()
    db.session.rollback()

    db.session.delete(entry)
    with pytest.raises(ValueError, match="cannot be changed"):
        db.session.commit()
    db.session.rollback()
