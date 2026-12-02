"""Time slots: morning (09-13), afternoon (13-17) and all_day (both halves).
Centre 2 (Farnworth Library Hall) has capacity 2 and opens 10:00-16:00."""

from datetime import time

from app import db
from models import CoolingCentre


def make_request(client):
    body = {"description": "d", "category": "Cooling Space", "area": "Bolton"}
    return client.post("/api/requests", json=body).get_json()["request_id"]


def book(client, slot, centre_id=2, spaces=1, field="time_slot"):
    return client.post("/api/bookings", json={
        "request_id": make_request(client), "centre_id": centre_id,
        "booking_date": "2026-12-01", field: slot, "spaces_required": spaces})


def test_morning_and_afternoon_do_not_share_capacity(seeded_client):
    for slot in ("morning", "morning", "afternoon", "afternoon"):
        assert book(seeded_client, slot).status_code == 201


def test_all_day_booking_uses_morning_and_afternoon_capacity(seeded_client):
    assert book(seeded_client, "all_day", spaces=2).status_code == 201
    assert book(seeded_client, "morning").status_code == 409
    assert book(seeded_client, "afternoon").status_code == 409


def test_all_day_needs_space_in_both_halves(seeded_client):
    assert book(seeded_client, "morning", spaces=2).status_code == 201
    r = book(seeded_client, "all_day")
    assert r.status_code == 409
    assert r.get_json()["available_spaces"] == 0


def test_all_day_reports_the_smaller_free_half(seeded_client):
    assert book(seeded_client, "morning").status_code == 201
    r = book(seeded_client, "all_day", spaces=2)
    assert r.status_code == 409
    assert r.get_json()["available_spaces"] == 1
    assert book(seeded_client, "all_day", spaces=1).status_code == 201


def test_dashboard_labels_and_old_field_name_still_work(seeded_client):
    r = book(seeded_client, "09:00-13:00", field="booking_time")
    assert r.status_code == 201
    body = r.get_json()
    assert body["time_slot"] == "morning"
    assert body["booking_time"] == "09:00-13:00"


def test_unknown_time_slot_is_rejected(seeded_client):
    for bad in ("evening", "am", "", 9):
        assert book(seeded_client, bad).status_code == 400


def test_missing_time_slot_is_rejected(seeded_client):
    r = seeded_client.post("/api/bookings", json={
        "request_id": make_request(seeded_client), "centre_id": 2,
        "booking_date": "2026-12-01"})
    assert r.status_code == 400


def test_centre_must_be_open_during_the_slot(seeded_client):
    db.session.add(CoolingCentre(name="Evening Hall", area="Bolton", capacity=5,
                                 opens_at=time(14, 0), closes_at=time(20, 0)))
    db.session.commit()
    evening_hall = 4
    r = book(seeded_client, "morning", centre_id=evening_hall)
    assert r.status_code == 409
    assert r.get_json()["opening_hours"] == "14:00-20:00"
    assert book(seeded_client, "all_day", centre_id=evening_hall).status_code == 409
    assert book(seeded_client, "afternoon", centre_id=evening_hall).status_code == 201


def test_partly_open_centre_can_take_the_slot(seeded_client):
    # Farnworth opens at 10:00, so it is open for part of the morning slot.
    assert book(seeded_client, "morning").status_code == 201


def test_reconfirming_all_day_checks_both_halves(seeded_client):
    first = book(seeded_client, "all_day").get_json()
    seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Cancelled"})
    assert book(seeded_client, "afternoon", spaces=2).status_code == 201
    r = seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Confirmed"})
    assert r.status_code == 409
