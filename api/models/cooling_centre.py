from extensions import db


class CoolingCentre(db.Model):
    __tablename__ = "cooling_centre"

    centre_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    area = db.Column(db.String(80), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    opening_hours = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="open")

    bookings = db.relationship("Booking", back_populates="cooling_centre", lazy=True)
