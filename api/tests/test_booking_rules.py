from app import db
from models import CoolingCentre


def make_request(client):
    body = {"description": "d", "category": "Cooling Space", "area": "Bolton"}
    return client.post("/api/requests", json=body).get_json()["request_id"]


def book(client, request_id, centre_id=2, date="2026-12-01", time="morning"):
    return client.post("/api/bookings", json={
        "request_id": request_id, "centre_id": centre_id,
        "booking_date": date, "booking_time": time})


def test_can_rebook_after_cancelling(seeded_client):
    rid = make_request(seeded_client)
    first = book(seeded_client, rid).get_json()
    seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Cancelled"})
    assert book(seeded_client, rid).status_code == 201


def test_rebooking_keeps_the_cancelled_booking_as_history(seeded_client):
    rid = make_request(seeded_client)
    first = book(seeded_client, rid, centre_id=1).get_json()
    seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Cancelled"})
    second = book(seeded_client, rid, centre_id=3).get_json()

    assert second["booking_id"] != first["booking_id"]
    old = seeded_client.get(f"/api/bookings/{first['booking_id']}").get_json()
    assert old["status"] == "Cancelled" and old["centre_id"] == 1
    assert second["status"] == "Confirmed" and second["centre_id"] == 3


def test_cannot_book_twice_while_a_booking_is_active(seeded_client):
    rid = make_request(seeded_client)
    assert book(seeded_client, rid).status_code == 201
    r = book(seeded_client, rid, centre_id=3)
    assert r.status_code == 409
    assert r.get_json() == {"error": "Support request already has an active booking"}


def test_cannot_reconfirm_old_booking_after_rebooking(seeded_client):
    rid = make_request(seeded_client)
    first = book(seeded_client, rid).get_json()
    seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Cancelled"})
    assert book(seeded_client, rid, centre_id=3).status_code == 201
    r = seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Confirmed"})
    assert r.status_code == 409


def test_database_allows_only_one_confirmed_booking_per_request(seeded_client):
    """Bypasses the API to show the partial unique index itself enforces it."""
    import pytest
    from datetime import date
    from sqlalchemy.exc import IntegrityError
    from models import Booking

    rid = make_request(seeded_client)
    row = dict(request_id=rid, centre_id=1, booking_date=date(2026, 12, 1),
               time_slot="morning", spaces_required=1)
    db.session.add_all([Booking(**row, status="Cancelled"),
                        Booking(**row, status="Cancelled"),
                        Booking(**row, status="Confirmed")])
    db.session.commit()  # repeated request_id is fine while only one is Confirmed

    db.session.add(Booking(**row, status="Confirmed"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_cannot_reconfirm_into_a_full_centre(seeded_client):
    first = book(seeded_client, make_request(seeded_client)).get_json()
    seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Cancelled"})
    for _ in range(2):  # centre 2 has capacity 2
        assert book(seeded_client, make_request(seeded_client)).status_code == 201
    r = seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Confirmed"})
    assert r.status_code == 409


def test_can_reconfirm_when_there_is_space(seeded_client):
    first = book(seeded_client, make_request(seeded_client)).get_json()
    seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Cancelled"})
    r = seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Confirmed"})
    assert r.status_code == 200


def test_cannot_reconfirm_into_a_closed_centre(seeded_client):
    first = book(seeded_client, make_request(seeded_client)).get_json()
    seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Cancelled"})
    db.session.get(CoolingCentre, 2).status = "closed"
    db.session.commit()
    r = seeded_client.patch(f"/api/bookings/{first['booking_id']}", json={"status": "Confirmed"})
    assert r.status_code == 409


def test_closed_centre_rejects_new_booking(seeded_client):
    db.session.get(CoolingCentre, 2).status = "closed"
    db.session.commit()
    assert book(seeded_client, make_request(seeded_client)).status_code == 409


def test_boolean_ids_are_rejected(seeded_client):
    r = seeded_client.post("/api/bookings", json={
        "request_id": True, "centre_id": 1,
        "booking_date": "2026-12-01", "booking_time": "morning"})
    assert r.status_code == 400

def test_booking_records_when_it_was_made(seeded_client):
    from datetime import datetime
    booking = book(seeded_client, make_request(seeded_client)).get_json()
    assert datetime.fromisoformat(booking["created_at"])
    fetched = seeded_client.get(f"/api/bookings/{booking['booking_id']}").get_json()
    assert fetched["created_at"] == booking["created_at"]
