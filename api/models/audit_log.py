from datetime import datetime, timezone

from sqlalchemy import event

from config import AUDIT_ACTIONS, AUDIT_ENTITY_TYPES
from extensions import db
from models.constraints import not_blank, one_of


def _utcnow():
    return datetime.now(timezone.utc)


class AuditLog(db.Model):
    """Append-only history of changes to support requests and bookings.

    entity_type + entity_id point at the changed record. This is a deliberate
    trade-off: one table can audit several entity types, but the database
    cannot enforce that link with a foreign key. Audit rows also outlive the
    records they describe, which a foreign key would not allow.
    """

    __tablename__ = "audit_log"

    audit_id = db.Column(db.Integer, primary_key=True)
    entity_type = db.Column(db.String(30), nullable=False)
    entity_id = db.Column(db.Integer, nullable=False)
    action = db.Column(db.String(20), nullable=False)
    # For "create": the new record's values. Otherwise only the fields that
    # changed, as {"field": {"old": ..., "new": ...}}.
    changes = db.Column(db.JSON, nullable=False)
    actor = db.Column(db.String(80), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)

    __table_args__ = (
        one_of("entity_type", AUDIT_ENTITY_TYPES, "ck_audit_entity_type"),
        one_of("action", AUDIT_ACTIONS, "ck_audit_action"),
        not_blank("actor", "ck_audit_actor_not_blank"),
        db.Index("ix_audit_entity", "entity_type", "entity_id"),
    )


@event.listens_for(AuditLog, "before_update")
@event.listens_for(AuditLog, "before_delete")
def _audit_rows_are_append_only(mapper, connection, target):
    raise ValueError("Audit records cannot be changed or deleted")
