"""Areas are a fixed list (Bolton, Farnworth, Horwich). The API still takes
and returns the area *name*, so the Django dashboard needs no changes."""

VALID = {"description": "Needs a cool place", "category": "Cooling Space", "area": "Bolton"}


def create(client, **overrides):
    return client.post("/api/requests", json={**VALID, **overrides})


def test_list_areas(client):
    r = client.get("/api/areas")
    assert r.status_code == 200
    assert [a["name"] for a in r.get_json()] == ["Bolton", "Farnworth", "Horwich"]


def test_area_is_matched_ignoring_case_and_spaces(client):
    assert create(client, area="  bolton ").get_json()["area"] == "Bolton"


def test_unknown_area_is_rejected_with_the_valid_list(client):
    r = create(client, area="Boltn")
    assert r.status_code == 400
    assert r.get_json() == {"error": "area must be one of ['Bolton', 'Farnworth', 'Horwich']"}


def test_update_area(client):
    rid = create(client).get_json()["request_id"]
    r = client.patch(f"/api/requests/{rid}", json={"area": "horwich"})
    assert r.status_code == 200
    assert r.get_json()["area"] == "Horwich"
