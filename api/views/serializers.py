from config import TIME_SLOTS


def _iso(value):
    return value.isoformat() if value else None


def serialize_request(record):
    return {
        "request_id": record.request_id,
        "description": record.description,
        "category": record.category,
        "area": record.area.name,
        "priority": record.priority,
        "status": record.status,
        "created_at": _iso(record.created_at),
        "updated_at": _iso(record.updated_at),
    }


def serialize_centre(record):
    return {
        "centre_id": record.centre_id,
        "name": record.name,
        "area": record.area.name,
        "capacity": record.capacity,
        "opens_at": f"{record.opens_at:%H:%M}",
        "closes_at": f"{record.closes_at:%H:%M}",
        # Kept for the Django dashboard, which displays this text.
        "opening_hours": record.opening_hours,
        "status": record.status,
    }


def serialize_booking(record):
    return {
        "booking_id": record.booking_id,
        "request_id": record.request_id,
        "centre_id": record.centre_id,
        "booking_date": _iso(record.booking_date),
        "time_slot": record.time_slot,
        # Display label, e.g. "09:00-13:00"; the Django dashboard shows this.
        "booking_time": TIME_SLOTS[record.time_slot][1],
        "spaces_required": record.spaces_required,
        "status": record.status,
        "created_at": _iso(record.created_at),
    }


def serialize_audit(record):
    return {
        "audit_id": record.audit_id,
        "entity_type": record.entity_type,
        "entity_id": record.entity_id,
        "action": record.action,
        "changes": record.changes,
        "actor": record.actor,
        "created_at": _iso(record.created_at),
    }


def serialize_area(record):
    return {"area_id": record.area_id, "name": record.name}
