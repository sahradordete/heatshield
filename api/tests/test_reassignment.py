"""US09: staff can move a confirmed booking to another cooling centre,
for example when its centre closes. Date, time slot and spaces stay the same.
Seeded centres: 1 Bolton (capacity 3, 09-17), 2 Farnworth (capacity 2, 10-16),
3 Horwich (capacity 4, 09-18)."""

from datetime import time

from app import db
from models import CoolingCentre


def make_request(client):
    body = {"description": "d", "category": "Cooling Space", "area": "Bolton"}
    return client.post("/api/requests", json=body).get_json()["request_id"]


def book(client, centre_id=1, slot="morning", spaces=1):
    r = client.post("/api/bookings", json={
        "request_id": make_request(client), "centre_id": centre_id,
        "booking_date": "2026-12-01", "time_slot": slot, "spaces_required": spaces})
    assert r.status_code == 201, r.get_json()
    return r.get_json()


def reassign(client, booking_id, centre_id):
    return client.patch(f"/api/bookings/{booking_id}", json={"centre_id": centre_id})


def test_reassign_to_another_centre(seeded_client):
    booking = book(seeded_client, centre_id=1, spaces=2)
    r = reassign(seeded_client, booking["booking_id"], 3)
    assert r.status_code == 200
    moved = r.get_json()
    assert moved["centre_id"] == 3
    # Everything else about the booking stays the same.
    for field in ("booking_id", "request_id", "booking_date", "time_slot", "spaces_required", "status"):
        assert moved[field] == booking[field]


def test_reassign_booking_away_from_a_closed_centre(seeded_client):
    """The main US08 + US09 flow: centre closes, staff move its bookings."""
    booking = book(seeded_client, centre_id=1)
    seeded_client.patch("/api/centres/1", json={"status": "closed"})
    assert reassign(seeded_client, booking["booking_id"], 3).status_code == 200


def test_reassigning_frees_space_at_the_old_centre(seeded_client):
    booking = book(seeded_client, centre_id=2, spaces=2)   # Farnworth now full
    reassign(seeded_client, booking["booking_id"], 3)
    book(seeded_client, centre_id=2, spaces=2)             # space is free again


def test_cannot_reassign_to_a_closed_centre(seeded_client):
    booking = book(seeded_client, centre_id=1)
    seeded_client.patch("/api/centres/3", json={"status": "closed"})
    r = reassign(seeded_client, booking["booking_id"], 3)
    assert r.status_code == 409
    assert r.get_json()["error"] == "Cooling centre is currently closed"


def test_cannot_reassign_to_a_full_centre(seeded_client):
    book(seeded_client, centre_id=2, spaces=2)             # Farnworth full
    booking = book(seeded_client, centre_id=1)
    r = reassign(seeded_client, booking["booking_id"], 2)
    assert r.status_code == 409
    assert r.get_json()["available_spaces"] == 0


def test_capacity_check_uses_the_same_time_slot(seeded_client):
    book(seeded_client, centre_id=2, slot="afternoon", spaces=2)  # Farnworth full in the afternoon only
    booking = book(seeded_client, centre_id=1, slot="morning")
    assert reassign(seeded_client, booking["booking_id"], 2).status_code == 200


def test_cannot_reassign_to_centre_not_open_during_the_slot(seeded_client):
    db.session.add(CoolingCentre(name="Evening Hall", area_id=1, capacity=5,
                                 opens_at=time(14), closes_at=time(20)))
    db.session.commit()
    booking = book(seeded_client, centre_id=1, slot="morning")
    r = reassign(seeded_client, booking["booking_id"], 4)
    assert r.status_code == 409
    assert "not open during this time slot" in r.get_json()["error"]


def test_only_confirmed_bookings_can_be_reassigned(seeded_client):
    booking = book(seeded_client, centre_id=1)
    seeded_client.patch(f"/api/bookings/{booking['booking_id']}", json={"status": "Cancelled"})
    r = reassign(seeded_client, booking["booking_id"], 3)
    assert r.status_code == 409
    assert r.get_json()["error"] == "Only confirmed bookings can be reassigned"


def test_reassign_to_same_centre_is_rejected(seeded_client):
    booking = book(seeded_client, centre_id=1)
    assert reassign(seeded_client, booking["booking_id"], 1).status_code == 400


def test_reassign_to_unknown_centre_or_booking(seeded_client):
    booking = book(seeded_client, centre_id=1)
    assert reassign(seeded_client, booking["booking_id"], 999).status_code == 404
    assert reassign(seeded_client, 999, 3).status_code == 404


def test_invalid_reassign_bodies_are_rejected(seeded_client):
    booking_id = book(seeded_client, centre_id=1)["booking_id"]
    for body in ({"centre_id": "3"}, {"centre_id": True}, {"centre_id": 3, "status": "Cancelled"}, {}):
        r = seeded_client.patch(f"/api/bookings/{booking_id}", json=body)
        assert r.status_code == 400, body
    assert seeded_client.get(f"/api/bookings/{booking_id}").get_json()["centre_id"] == 1


def test_reassignment_is_audited(seeded_client):
    booking = book(seeded_client, centre_id=1)
    reassign(seeded_client, booking["booking_id"], 3)
    [entry] = seeded_client.get(
        f"/api/audit?entity_type=booking&entity_id={booking['booking_id']}&action=reassign").get_json()
    assert entry["changes"] == {
        "centre_id": {"old": 1, "new": 3},
        "centre_name": {"old": "Bolton Community Centre", "new": "Horwich Leisure Hall"},
    }


def test_failed_reassignment_changes_nothing(seeded_client):
    book(seeded_client, centre_id=2, spaces=2)
    booking = book(seeded_client, centre_id=1)
    reassign(seeded_client, booking["booking_id"], 2)       # refused: full
    assert seeded_client.get(f"/api/bookings/{booking['booking_id']}").get_json()["centre_id"] == 1
    assert seeded_client.get("/api/audit?action=reassign").get_json() == []


def test_cancel_and_reconfirm_still_work(seeded_client):
    booking_id = book(seeded_client, centre_id=1)["booking_id"]
    assert seeded_client.patch(f"/api/bookings/{booking_id}", json={"status": "Cancelled"}).status_code == 200
    assert seeded_client.patch(f"/api/bookings/{booking_id}", json={"status": "Confirmed"}).status_code == 200
