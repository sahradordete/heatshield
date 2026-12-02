from flask import Blueprint, jsonify, request

from extensions import db
from models import CoolingCentre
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
      - name: status
        in: query
        type: string
        enum: ["open", "closed"]
    responses:
      200:
        description: List of cooling centres
    """
    query = db.select(CoolingCentre)

    for field in ("area", "status"):
        value = request.args.get(field)
        if value:
            query = query.where(getattr(CoolingCentre, field) == value)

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
