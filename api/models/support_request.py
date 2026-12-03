from datetime import datetime, timezone

from config import CATEGORIES, PRIORITIES, REQUEST_STATUSES
from extensions import db
from models.constraints import not_blank, one_of


def _utcnow():
    return datetime.now(timezone.utc)


class SupportRequest(db.Model):
    __tablename__ = "support_request"
    __table_args__ = (
        one_of("category", CATEGORIES, "ck_request_category"),
        one_of("priority", PRIORITIES, "ck_request_priority"),
        one_of("status", REQUEST_STATUSES, "ck_request_status"),
        not_blank("description", "ck_request_description_not_blank"),
    )

    request_id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    area_id = db.Column(
        db.Integer, db.ForeignKey("area.area_id"), nullable=False, index=True
    )
    priority = db.Column(db.String(20), nullable=False, default="medium")
    status = db.Column(db.String(20), nullable=False, default="new")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=_utcnow, onupdate=_utcnow
    )

    area = db.relationship("Area")

    # One-to-many: all bookings ever made for this request, oldest first.
    bookings = db.relationship(
        "Booking", back_populates="support_request", order_by="Booking.booking_id"
    )

    @property
    def active_booking(self):
        """The Confirmed booking for this request, or None."""
        return next((b for b in self.bookings if b.status == "Confirmed"), None)
