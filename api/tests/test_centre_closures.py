"""US08: staff can close and reopen cooling centres.
Seeded centres: 1 Bolton (capacity 3), 2 Farnworth (capacity 2), 3 Horwich (capacity 4)."""


def make_request(client):
    body = {"description": "d", "category": "Cooling Space", "area": "Bolton"}
    return client.post("/api/requests", json=body).get_json()["request_id"]


def book(client, centre_id=1, slot="morning"):
    return client.post("/api/bookings", json={
        "request_id": make_request(client), "centre_id": centre_id,
        "booking_date": "2026-12-01", "time_slot": slot})


def close(client, centre_id=1):
    return client.patch(f"/api/centres/{centre_id}", json={"status": "closed"})


def test_close_and_reopen_a_centre(seeded_client):
    r = close(seeded_client)
    assert r.status_code == 200
    assert r.get_json()["status"] == "closed"
    assert seeded_client.get("/api/centres/1").get_json()["status"] == "closed"

    r = seeded_client.patch("/api/centres/1", json={"status": "open"})
    assert r.status_code == 200
    assert r.get_json()["status"] == "open"


def test_closed_centre_refuses_new_bookings(seeded_client):
    close(seeded_client)
    r = book(seeded_client)
    assert r.status_code == 409
    assert r.get_json()["error"] == "Cooling centre is currently closed"


def test_closing_keeps_existing_bookings(seeded_client):
    booking = book(seeded_client).get_json()
    close(seeded_client)
    # Not cancelled: staff decide what to do (US09 reassignment).
    after = seeded_client.get(f"/api/bookings/{booking['booking_id']}").get_json()
    assert after["status"] == "Confirmed"
    assert after["centre_id"] == 1


def test_reopened_centre_takes_bookings_again(seeded_client):
    close(seeded_client)
    seeded_client.patch("/api/centres/1", json={"status": "open"})
    assert book(seeded_client).status_code == 201


def test_invalid_centre_updates_are_rejected(seeded_client):
    bad_bodies = [
        {"status": "shut"},                      # not an allowed status
        {"status": "closed", "capacity": 10},    # only status can be changed
        {"capacity": 10},
        {},
    ]
    for body in bad_bodies:
        assert seeded_client.patch("/api/centres/1", json=body).status_code == 400
    assert seeded_client.get("/api/centres/1").get_json()["status"] == "open"


def test_unknown_centre_returns_404(seeded_client):
    assert close(seeded_client, centre_id=999).status_code == 404


def test_closing_is_audited(seeded_client):
    close(seeded_client)
    [entry] = seeded_client.get("/api/audit?entity_type=cooling_centre&entity_id=1").get_json()
    assert entry["action"] == "update"
    assert entry["changes"] == {"status": {"old": "open", "new": "closed"}}


def test_closing_an_already_closed_centre_adds_no_audit_record(seeded_client):
    close(seeded_client)
    close(seeded_client)
    assert len(seeded_client.get("/api/audit?entity_type=cooling_centre").get_json()) == 1
