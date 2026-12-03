import pytest

from app import app, db
from models import SupportRequest


@pytest.mark.parametrize(
    "description, expected_category, expected_priority",
    [
        (
            "Urgent transport to a cooling centre is needed",
            "Cooling Space",
            "high",
        ),
        (
            "An elderly resident needs access to a cooling space",
            "Cooling Space",
            "medium",
        ),
        (
            "A resident needs a cooling space during the heatwave",
            "Cooling Space",
            "low",
        ),
        (
            "A resident needs food delivery",
            "Practical Assistance",
            "low",
        ),
        (
            "An elderly resident needs prescription collection",
            "Practical Assistance",
            "medium",
        ),
        (
            "Shopping assistance is needed for an older person",
            "Practical Assistance",
            "medium",
        ),
        (
            "A welfare visit is needed for someone living alone",
            "Welfare",
            "medium",
        ),
        (
            "A resident has collapsed and needs a welfare check",
            "Welfare",
            "high",
        ),
        (
            "Urgent welfare support is needed because the resident has no water",
            "Welfare",
            "high",
        ),
        (
            "A resident would like a general welfare check",
            "Welfare",
            "low",
        ),
    ],
)
def test_heatwave_triage_scenarios(
    client, description, expected_category, expected_priority
):
    response = client.post(
        "/api/triage",
        json={"description": description},
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["category"] == expected_category
    assert result["priority"] == expected_priority
    assert result["rationale"]
    assert result["source"] == "rule-based-fallback"


def test_triage_does_not_save_to_database(client):
    with app.app_context():
        before = len(db.session.scalars(db.select(SupportRequest)).all())

    response = client.post(
        "/api/triage",
        json={"description": "An elderly resident needs a cooling centre"},
    )

    assert response.status_code == 200

    with app.app_context():
        after = len(db.session.scalars(db.select(SupportRequest)).all())

    assert after == before


def test_triage_rejects_missing_description(client):
    response = client.post("/api/triage", json={})

    assert response.status_code == 400


def test_triage_rejects_empty_description(client):
    response = client.post("/api/triage", json={"description": "   "})

    assert response.status_code == 400


def test_triage_rejects_non_string_description(client):
    response = client.post("/api/triage", json={"description": 123})

    assert response.status_code == 400


def test_triage_rejects_non_json_request(client):
    response = client.post(
        "/api/triage",
        data="not json",
        content_type="text/plain",
    )

    assert response.status_code == 400
