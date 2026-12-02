from extensions import db


class Booking(db.Model):
    __tablename__ = "booking"

    booking_id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(
        db.Integer,
        db.ForeignKey("support_request.request_id"),
        nullable=False,
        unique=True,
    )
    centre_id = db.Column(
        db.Integer, db.ForeignKey("cooling_centre.centre_id"), nullable=False
    )
    booking_date = db.Column(db.Date, nullable=False)
    booking_time = db.Column(db.String(50), nullable=False)
    spaces_required = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(20), nullable=False, default="Confirmed")

    support_request = db.relationship("SupportRequest", back_populates="booking")
    cooling_centre = db.relationship("CoolingCentre", back_populates="bookings")
