import pytest


@pytest.fixture
def seeded_client(client):
    from app import seed_centres
    seed_centres()
    return client


def test_list_centres(seeded_client):
    r = seeded_client.get("/api/centres")
    assert r.status_code == 200
    assert len(r.get_json()) == 3


def test_centre_has_expected_fields(seeded_client):
    centre = seeded_client.get("/api/centres/1").get_json()
    expected = {"centre_id", "name", "area", "capacity", "opens_at", "closes_at",
                "opening_hours", "status"}
    assert expected <= centre.keys()
    assert centre["status"] == "open"


def test_get_centre_not_found(seeded_client):
    r = seeded_client.get("/api/centres/999")
    assert r.status_code == 404
    assert r.get_json() == {"error": "Centre not found"}

def test_centre_returns_separate_opening_times(seeded_client):
    centre = seeded_client.get("/api/centres/1").get_json()
    assert centre["opens_at"] == "09:00"
    assert centre["closes_at"] == "17:00"
    # Still sent for the Django dashboard, built from the two fields.
    assert centre["opening_hours"] == "09:00-17:00"


def test_database_rejects_centre_closing_before_it_opens(client):
    """Bypasses the API to show the CHECK constraint itself enforces it."""
    from datetime import time
    from sqlalchemy.exc import IntegrityError
    from app import db
    from models import CoolingCentre

    db.session.add(CoolingCentre(name="Backwards Hall", area="Bolton", capacity=2,
                                 opens_at=time(17, 0), closes_at=time(9, 0)))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()
