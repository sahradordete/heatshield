"""Areas are a fixed list (Bolton, Farnworth, Horwich). The API still takes
and returns the area *name*, so the Django dashboard needs no changes."""

VALID = {"description": "Needs a cool place", "category": "Cooling Space", "area": "Bolton"}


def create(client, **overrides):
    return client.post("/api/requests", json={**VALID, **overrides})


def test_list_areas(client):
    r = client.get("/api/areas")
    assert r.status_code == 200
    assert [a["name"] for a in r.get_json()] == ["Bolton", "Farnworth", "Horwich"]


def test_request_json_still_uses_the_area_name(client):
    body = create(client).get_json()
    assert body["area"] == "Bolton"
    assert "area_id" not in body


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


def test_update_to_unknown_area_is_rejected(client):
    rid = create(client).get_json()["request_id"]
    assert client.patch(f"/api/requests/{rid}", json={"area": "Leeds"}).status_code == 400
    assert client.get(f"/api/requests/{rid}").get_json()["area"] == "Bolton"


def test_area_change_is_audited_by_name(client):
    rid = create(client).get_json()["request_id"]
    client.patch(f"/api/requests/{rid}", json={"area": "Farnworth"})
    [entry] = client.get(f"/api/audit?entity_id={rid}&action=update").get_json()
    assert entry["changes"] == {"area": {"old": "Bolton", "new": "Farnworth"}}


def test_filter_requests_by_area(client):
    create(client, area="Bolton")
    create(client, area="Horwich")
    names = [r["area"] for r in client.get("/api/requests?area=bolton").get_json()]
    assert names == ["Bolton"]


def test_filter_centres_by_area(seeded_client):
    centres = seeded_client.get("/api/centres?area=Farnworth").get_json()
    assert [c["name"] for c in centres] == ["Farnworth Library Hall"]
    assert centres[0]["area"] == "Farnworth"
