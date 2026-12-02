"""View layer: in a REST API the "view" is the JSON representation sent to
the client (the Django frontend). Controllers call these instead of building
dicts themselves, so the response shape is defined in one place."""

from views.serializers import (
    serialize_area,
    serialize_audit,
    serialize_booking,
    serialize_centre,
    serialize_request,
)

__all__ = [
    "serialize_area",
    "serialize_request",
    "serialize_centre",
    "serialize_booking",
    "serialize_audit",
]
