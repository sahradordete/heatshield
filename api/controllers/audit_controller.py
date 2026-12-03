from flask import Blueprint, jsonify, request

from config import AUDIT_ACTIONS, AUDIT_ENTITY_TYPES
from extensions import db
from models import AuditLog
from views import serialize_audit

# Read-only on purpose: audit records are only ever created by the API
# itself, never changed or deleted.
audit_bp = Blueprint("audit", __name__, url_prefix="/api/audit")


@audit_bp.get("")
def list_audit_records():
    """Retrieve audit records, newest first (with optional filters)
    ---
    tags:
      - Audit Log
    parameters:
      - name: entity_type
        in: query
        type: string
        enum: ["support_request", "booking", "cooling_centre"]
      - name: entity_id
        in: query
        type: integer
      - name: action
        in: query
        type: string
        enum: ["create", "update", "cancel", "confirm", "reassign"]
    responses:
      200:
        description: List of audit records
      400:
        description: Invalid filter value
    """
    query = db.select(AuditLog)

    entity_type = request.args.get("entity_type")
    if entity_type:
        if entity_type not in AUDIT_ENTITY_TYPES:
            return (
                jsonify({"error": f"entity_type must be one of {list(AUDIT_ENTITY_TYPES)}"}),
                400,
            )
        query = query.where(AuditLog.entity_type == entity_type)

    if "entity_id" in request.args:
        entity_id = request.args.get("entity_id", type=int)
        if entity_id is None:
            return jsonify({"error": "entity_id must be an integer"}), 400
        query = query.where(AuditLog.entity_id == entity_id)

    action = request.args.get("action")
    if action:
        if action not in AUDIT_ACTIONS:
            return (
                jsonify({"error": f"action must be one of {list(AUDIT_ACTIONS)}"}),
                400,
            )
        query = query.where(AuditLog.action == action)

    records = db.session.scalars(query.order_by(AuditLog.audit_id.desc())).all()
    return jsonify([serialize_audit(r) for r in records]), 200
