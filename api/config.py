"""App configuration and domain constants shared across the API."""

import os


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///heatshield.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False


# Domain constants (allowed values for validation and Swagger enums)
CATEGORIES = ("Welfare", "Cooling Space", "Practical Assistance")
PRIORITIES = ("low", "medium", "high")
REQUEST_STATUSES = ("new", "in_progress", "completed")
CENTRE_STATUSES = ("open", "closed")
BOOKING_STATUSES = ("Confirmed", "Cancelled")

ALLOWED_REQUEST_FIELDS = {
    "category": CATEGORIES,
    "priority": PRIORITIES,
    "status": REQUEST_STATUSES,
}
