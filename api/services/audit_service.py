"""Writing audit records.

Controllers call these *before* committing, so the audit row is saved in the
same transaction as the change: either both are saved or neither is.
"""

from config import DEFAULT_ACTOR
from extensions import db
from models import AuditLog


def record_create(entity_type, entity_id, values, actor=DEFAULT_ACTOR):
    """Log a new record. `values` is the record's JSON representation."""
    _add(entity_type, entity_id, "create", values, actor)


def record_changes(entity_type, entity_id, action, changes, actor=DEFAULT_ACTOR):
    """Log changed fields as {"field": {"old": x, "new": y}}.
    Does nothing if nothing actually changed."""
    if changes:
        _add(entity_type, entity_id, action, changes, actor)


def diff(record, new_values):
    """Compare a model's current values with `new_values` and return only
    the fields that would change, as {"field": {"old": x, "new": y}}."""
    return {
        field: {"old": getattr(record, field), "new": value}
        for field, value in new_values.items()
        if getattr(record, field) != value
    }


def _add(entity_type, entity_id, action, changes, actor):
    db.session.add(
        AuditLog(
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            changes=changes,
            actor=actor,
        )
    )
