"""Initial data for an empty database."""

from extensions import db
from models import CoolingCentre

SEED_CENTRES = [
    ("Bolton Community Centre", "Bolton", 3, "09:00-17:00"),
    ("Farnworth Library Hall", "Farnworth", 2, "10:00-16:00"),
    ("Horwich Leisure Hall", "Horwich", 4, "09:00-18:00"),
]


def seed_centres():
    """Populate initial cooling centres if the table is empty."""
    if db.session.scalar(db.select(db.func.count(CoolingCentre.centre_id))) == 0:
        for name, area, capacity, hours in SEED_CENTRES:
            db.session.add(
                CoolingCentre(
                    name=name,
                    area=area,
                    capacity=capacity,
                    opening_hours=hours,
                    status="open",
                )
            )
        db.session.commit()
