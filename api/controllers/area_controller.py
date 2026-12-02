from flask import Blueprint, jsonify

from extensions import db
from models import Area
from views import serialize_area

areas_bp = Blueprint("areas", __name__, url_prefix="/api/areas")


@areas_bp.get("")
def list_areas():
    """Retrieve the areas HeatShield serves
    ---
    tags:
      - Areas
    responses:
      200:
        description: List of areas, for dropdowns and validation
    """
    records = db.session.scalars(db.select(Area).order_by(Area.name)).all()
    return jsonify([serialize_area(r) for r in records]), 200
