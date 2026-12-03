from flask import Blueprint, jsonify, request

from config import CENTRE_STATUSES
from extensions import db
from models import Area, CoolingCentre
from services.audit_service import diff, record_changes
from views import serialize_centre

centres_bp = Blueprint("centres", __name__, url_prefix="/api/centres")


@centres_bp.get("")
def list_centres():
    """Retrieve all cooling centres (with optional filters)
    ---
    tags:
      - Cooling Centres
    parameters:
      - name: area
        in: query
        type: string
        enum: ["Bolton", "Farnworth", "Horwich"]
      - name: status
        in: query
        type: string
        enum: ["open", "closed"]
    responses:
      200:
        description: List of cooling centres
    """
    query = db.select(CoolingCentre)

    status = request.args.get("status")
    if status:
        query = query.where(CoolingCentre.status == status)

    area_name = request.args.get("area")
    if area_name:
        query = query.join(Area).where(
            db.func.lower(Area.name) == area_name.strip().lower()
        )

    records = db.session.scalars(query.order_by(CoolingCentre.centre_id)).all()
    return jsonify([serialize_centre(r) for r in records]), 200


@centres_bp.get("/<int:centre_id>")
def get_centre(centre_id):
    """Retrieve a single cooling centre by ID
    ---
    tags:
      - Cooling Centres
    parameters:
      - name: centre_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Cooling centre details
      404:
        description: Centre not found
    """
    record = db.session.get(CoolingCentre, centre_id)
    if record is None:
        return jsonify({"error": "Centre not found"}), 404
    return jsonify(serialize_centre(record)), 200


@centres_bp.patch("/<int:centre_id>")
def update_centre(centre_id):
    """Open or close a cooling centre (US08 centre closures)
    ---
    tags:
      - Cooling Centres
    description: >-
      Closing a centre does not cancel its bookings. New bookings and
      reassignments to a closed centre are refused, and staff can move its
      existing confirmed bookings with PATCH /api/bookings/{id} {"centre_id"}.
    parameters:
      - name: centre_id
        in: path
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - status
          properties:
            status:
              type: string
              enum: ["open", "closed"]
    responses:
      200:
        description: Centre updated
      400:
        description: Invalid body or status
      404:
        description: Centre not found
    """
    record = db.session.get(CoolingCentre, centre_id)
    if record is None:
        return jsonify({"error": "Centre not found"}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or set(data) != {"status"}:
        return jsonify({"error": "Send only the status field"}), 400

    status = data["status"]
    if status not in CENTRE_STATUSES:
        return (
            jsonify({"error": f"status must be one of {list(CENTRE_STATUSES)}"}),
            400,
        )

    # Only audited if it actually changes (closing a closed centre is a no-op).
    record_changes("cooling_centre", centre_id, "update", diff(record, {"status": status}))
    record.status = status
    db.session.commit()
    return jsonify(serialize_centre(record)), 200
