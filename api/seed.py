"""Initial data for an empty database."""

from datetime import time

from extensions import db
from models import Area, CoolingCentre

# (name, area, capacity, opens_at, closes_at)
SEED_CENTRES = [
    ("Bolton Community Centre", "Bolton", 3, time(9, 0), time(17, 0)),
    ("Farnworth Library Hall", "Farnworth", 2, time(10, 0), time(16, 0)),
    ("Horwich Leisure Hall", "Horwich", 4, time(9, 0), time(18, 0)),
]


def seed_centres():
    """Populate initial cooling centres if the table is empty."""
    if db.session.scalar(db.select(db.func.count(CoolingCentre.centre_id))) == 0:
        for name, area, capacity, opens_at, closes_at in SEED_CENTRES:
            db.session.add(
                CoolingCentre(
                    name=name,
                    area=Area.find_by_name(area),
                    capacity=capacity,
                    opens_at=opens_at,
                    closes_at=closes_at,
                    status="open",
                )
            )
        db.session.commit()
