from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def health():
    """Health check endpoint
    ---
    tags:
      - System
    responses:
      200:
        description: API is running
    """
    return jsonify({"status": "ok"}), 200
