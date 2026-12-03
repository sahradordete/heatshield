"""App configuration and domain constants shared across the API."""

import os
from datetime import time


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///heatshield.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False


# Domain constants (allowed values for validation and Swagger enums)
CATEGORIES = ("Welfare", "Cooling Space", "Practical Assistance")
PRIORITIES = ("low", "medium", "high")
REQUEST_STATUSES = ("new", "in_progress", "completed")
CENTRE_STATUSES = ("open", "closed")
BOOKING_STATUSES = ("Confirmed", "Cancelled")

# Areas served. Stored in the area table; requests and centres reference it.
AREAS = ("Bolton", "Farnworth", "Horwich")

# Booking time slots. A day has two halves; "all_day" covers both, so it
# uses capacity in the morning AND the afternoon.
DAY_HALVES = {
    "morning": (time(9, 0), time(13, 0)),
    "afternoon": (time(13, 0), time(17, 0)),
}
TIME_SLOTS = {
    # slot key: (halves it covers, display label)
    "morning": (("morning",), "09:00-13:00"),
    "afternoon": (("afternoon",), "13:00-17:00"),
    "all_day": (("morning", "afternoon"), "09:00-17:00"),
}
# The Django dashboard sends the display labels, so accept those too.
SLOT_BY_LABEL = {label: slot for slot, (_, label) in TIME_SLOTS.items()}

# Audit log: which records are audited and what can happen to them.
AUDIT_ENTITY_TYPES = ("support_request", "booking", "cooling_centre")
AUDIT_ACTIONS = ("create", "update", "cancel", "confirm", "reassign")
# No login yet, so every change is recorded as made by "staff". When
# authentication is added this becomes the logged-in user.
DEFAULT_ACTOR = "staff"

ALLOWED_REQUEST_FIELDS = {
    "category": CATEGORIES,
    "priority": PRIORITIES,
    "status": REQUEST_STATUSES,
}
