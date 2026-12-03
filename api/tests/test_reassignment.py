"""US09: staff can move a confirmed booking to another cooling centre,
for example when its centre closes. Date, time slot and spaces stay the same.
Seeded centres: 1 Bolton (capacity 3, 09-17), 2 Farnworth (capacity 2, 10-16),
3 Horwich (capacity 4, 09-18)."""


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
    # A refused move changes nothing and leaves no audit record.
    assert seeded_client.get(f"/api/bookings/{booking['booking_id']}").get_json()["centre_id"] == 1
    assert seeded_client.get("/api/audit?action=reassign").get_json() == []


def test_only_confirmed_bookings_can_be_reassigned(seeded_client):
    booking = book(seeded_client, centre_id=1)
    seeded_client.patch(f"/api/bookings/{booking['booking_id']}", json={"status": "Cancelled"})
    r = reassign(seeded_client, booking["booking_id"], 3)
    assert r.status_code == 409
    assert r.get_json()["error"] == "Only confirmed bookings can be reassigned"


def test_invalid_reassign_bodies_are_rejected(seeded_client):
    booking_id = book(seeded_client, centre_id=1)["booking_id"]
    for body in ({"centre_id": "3"}, {"centre_id": True}, {"centre_id": 3, "status": "Cancelled"}, {}):
        r = seeded_client.patch(f"/api/bookings/{booking_id}", json=body)
        assert r.status_code == 400, body
    assert seeded_client.get(f"/api/bookings/{booking_id}").get_json()["centre_id"] == 1
