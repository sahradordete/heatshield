from config import BOOKING_STATUSES
from extensions import db
from models.constraints import not_blank, one_of


class Booking(db.Model):
    __tablename__ = "booking"

    booking_id = db.Column(db.Integer, primary_key=True)
    # Not unique: a request can have many bookings over time (cancelled ones
    # are kept as history). The index below allows only one *Confirmed* one.
    request_id = db.Column(
        db.Integer,
        db.ForeignKey("support_request.request_id"),
        nullable=False,
        index=True,
    )
    centre_id = db.Column(
        db.Integer, db.ForeignKey("cooling_centre.centre_id"), nullable=False
    )
    booking_date = db.Column(db.Date, nullable=False)
    booking_time = db.Column(db.String(50), nullable=False)
    spaces_required = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(20), nullable=False, default="Confirmed")

    __table_args__ = (
        # Partial unique index: request_id must be unique among Confirmed
        # bookings only. Cancelled bookings may repeat the request_id.
        db.Index(
            "uq_one_confirmed_booking_per_request",
            "request_id",
            unique=True,
            sqlite_where=db.text("status = 'Confirmed'"),
            postgresql_where=db.text("status = 'Confirmed'"),
        ),
        db.CheckConstraint("spaces_required >= 1", name="ck_booking_spaces_positive"),
        one_of("status", BOOKING_STATUSES, "ck_booking_status"),
        not_blank("booking_time", "ck_booking_time_not_blank"),
    )

    support_request = db.relationship("SupportRequest", back_populates="bookings")
    cooling_centre = db.relationship("CoolingCentre", back_populates="bookings")
