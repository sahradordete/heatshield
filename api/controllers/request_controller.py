from flask import Blueprint, jsonify, request

from config import ALLOWED_REQUEST_FIELDS, AREAS
from extensions import db
from models import Area, SupportRequest
from services.audit_service import diff, record_changes, record_create
from services.validation import is_text
from views import serialize_request

requests_bp = Blueprint("requests", __name__, url_prefix="/api/requests")

UPDATABLE_FIELDS = ("description", "category", "area", "priority", "status")


def _audit_values(record):
    """What the audit log stores for a new request (timestamps are already
    in the audit row's own created_at)."""
    values = serialize_request(record)
    values.pop("created_at", None)
    values.pop("updated_at", None)
    return values


def _area_error():
    return jsonify({"error": f"area must be one of {list(AREAS)}"}), 400


def _enum_error(field):
    allowed = list(ALLOWED_REQUEST_FIELDS[field])
    return jsonify({"error": f"{field} must be one of {allowed}"}), 400


@requests_bp.get("")
def list_requests():
    """Retrieve all support requests (with optional filters)
    ---
    tags:
      - Support Requests
    parameters:
      - name: category
        in: query
        type: string
        enum: ["Welfare", "Cooling Space", "Practical Assistance"]
      - name: area
        in: query
        type: string
        enum: ["Bolton", "Farnworth", "Horwich"]
      - name: priority
        in: query
        type: string
        enum: ["low", "medium", "high"]
      - name: status
        in: query
        type: string
        enum: ["new", "in_progress", "completed"]
    responses:
      200:
        description: List of support requests
    """
    query = db.select(SupportRequest)

    for field in ("category", "priority", "status"):
        value = request.args.get(field)
        if value:
            query = query.where(getattr(SupportRequest, field) == value)

    area_name = request.args.get("area")
    if area_name:
        query = query.join(Area).where(
            db.func.lower(Area.name) == area_name.strip().lower()
        )

    records = db.session.scalars(query.order_by(SupportRequest.request_id)).all()
    return jsonify([serialize_request(r) for r in records]), 200


@requests_bp.get("/<int:request_id>")
def get_request(request_id):
    """Retrieve a single support request by ID
    ---
    tags:
      - Support Requests
    parameters:
      - name: request_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Support request details
      404:
        description: Request not found
    """
    record = db.session.get(SupportRequest, request_id)
    if record is None:
        return jsonify({"error": "Request not found"}), 404
    return jsonify(serialize_request(record)), 200


@requests_bp.post("")
def create_request():
    """Create a new support request
    ---
    tags:
      - Support Requests
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - description
            - category
            - area
          properties:
            description:
              type: string
              example: Elderly resident requires transport to a cooling centre
            category:
              type: string
              enum: ["Welfare", "Cooling Space", "Practical Assistance"]
              example: Cooling Space
            area:
              type: string
              enum: ["Bolton", "Farnworth", "Horwich"]
              example: Bolton
            priority:
              type: string
              enum: ["low", "medium", "high"]
              default: medium
            status:
              type: string
              enum: ["new", "in_progress", "completed"]
              default: new
    responses:
      201:
        description: Support request created
      400:
        description: Validation error
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Send a JSON object"}), 400

    for field in ("description", "category", "area"):
        if not is_text(data.get(field)):
            return jsonify({"error": f"{field} is required"}), 400

    for field in ("priority", "status"):
        if field in data and not is_text(data[field]):
            return jsonify({"error": f"{field} must be text"}), 400

    for field, allowed in ALLOWED_REQUEST_FIELDS.items():
        value = data.get(field)
        if value is not None and value.strip() not in allowed:
            return _enum_error(field)

    area = Area.find_by_name(data["area"])
    if area is None:
        return _area_error()

    record = SupportRequest(
        description=data["description"].strip(),
        category=data["category"].strip(),
        area=area,
        priority=data.get("priority", "medium").strip(),
        status=data.get("status", "new").strip(),
    )
    db.session.add(record)
    db.session.flush()  # assigns request_id, still inside the transaction
    record_create("support_request", record.request_id, _audit_values(record))
    db.session.commit()
    return jsonify(serialize_request(record)), 201


@requests_bp.patch("/<int:request_id>")
def update_request(request_id):
    """Partially update an existing support request
    ---
    tags:
      - Support Requests
    parameters:
      - name: request_id
        in: path
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            description:
              type: string
            category:
              type: string
              enum: ["Welfare", "Cooling Space", "Practical Assistance"]
            area:
              type: string
              enum: ["Bolton", "Farnworth", "Horwich"]
            priority:
              type: string
              enum: ["low", "medium", "high"]
            status:
              type: string
              enum: ["new", "in_progress", "completed"]
    responses:
      200:
        description: Support request updated
      400:
        description: Validation error
      404:
        description: Request not found
    """
    record = db.session.get(SupportRequest, request_id)
    if record is None:
        return jsonify({"error": "Request not found"}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Send fields to update as JSON"}), 400

    # Validate every field before changing anything.
    new_values = {}
    new_area = None
    for field, value in data.items():
        if field not in UPDATABLE_FIELDS:
            return jsonify({"error": f"Cannot update {field}"}), 400
        if not is_text(value):
            return jsonify({"error": f"{field} must contain text"}), 400
        if field == "area":
            new_area = Area.find_by_name(value)
            if new_area is None:
                return _area_error()
            continue
        if (
            field in ALLOWED_REQUEST_FIELDS
            and value.strip() not in ALLOWED_REQUEST_FIELDS[field]
        ):
            return _enum_error(field)
        new_values[field] = value.strip()

    changes = diff(record, new_values)
    if new_area is not None and new_area.area_id != record.area_id:
        # Audit the area by name, not by ID, so the history is readable.
        changes["area"] = {"old": record.area.name, "new": new_area.name}
        record.area = new_area

    record_changes("support_request", request_id, "update", changes)
    for field, value in new_values.items():
        setattr(record, field, value)

    db.session.commit()
    return jsonify(serialize_request(record)), 200
