from config import CENTRE_STATUSES
from extensions import db
from models.constraints import not_blank, one_of


class CoolingCentre(db.Model):
    __tablename__ = "cooling_centre"

    centre_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    area = db.Column(db.String(80), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    # Two atomic time values instead of one "09:00-17:00" string, so the
    # database can compare them and bookings can be checked against them.
    opens_at = db.Column(db.Time, nullable=False)
    closes_at = db.Column(db.Time, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="open")

    __table_args__ = (
        db.CheckConstraint("closes_at > opens_at", name="ck_centre_closes_after_opens"),
        db.CheckConstraint("capacity > 0", name="ck_centre_capacity_positive"),
        one_of("status", CENTRE_STATUSES, "ck_centre_status"),
        not_blank("name", "ck_centre_name_not_blank"),
        not_blank("area", "ck_centre_area_not_blank"),
    )

    bookings = db.relationship("Booking", back_populates="cooling_centre", lazy=True)

    @property
    def opening_hours(self):
        """Display text, e.g. "09:00-17:00" (derived, not stored)."""
        return f"{self.opens_at:%H:%M}-{self.closes_at:%H:%M}"
