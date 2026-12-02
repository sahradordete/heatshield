from datetime import date

from flask import Blueprint, jsonify, request

from config import BOOKING_STATUSES
from extensions import db
from models import Booking, CoolingCentre, SupportRequest
from services.booking_service import check_centre_can_take
from services.validation import is_int, is_text
from views import serialize_booking

bookings_bp = Blueprint("bookings", __name__, url_prefix="/api/bookings")


@bookings_bp.get("")
def list_bookings():
    """Retrieve all bookings (with optional filters)
    ---
    tags:
      - Bookings
    parameters:
      - name: centre_id
        in: query
        type: integer
      - name: status
        in: query
        type: string
        enum: ["Confirmed", "Cancelled"]
    responses:
      200:
        description: List of bookings
    """
    query = db.select(Booking)

    centre_id = request.args.get("centre_id", type=int)
    if centre_id is not None:
        query = query.where(Booking.centre_id == centre_id)

    status = request.args.get("status")
    if status:
        query = query.where(Booking.status == status)

    records = db.session.scalars(query.order_by(Booking.booking_id)).all()
    return jsonify([serialize_booking(r) for r in records]), 200


@bookings_bp.get("/<int:booking_id>")
def get_booking(booking_id):
    """Retrieve a single booking by ID
    ---
    tags:
      - Bookings
    parameters:
      - name: booking_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Booking details
      404:
        description: Booking not found
    """
    record = db.session.get(Booking, booking_id)
    if record is None:
        return jsonify({"error": "Booking not found"}), 404
    return jsonify(serialize_booking(record)), 200


@bookings_bp.post("")
def create_booking():
    """Create a new cooling centre booking (subject to availability and capacity)
    ---
    tags:
      - Bookings
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - request_id
            - centre_id
            - booking_date
            - booking_time
          properties:
            request_id:
              type: integer
              example: 1
            centre_id:
              type: integer
              example: 1
            booking_date:
              type: string
              format: date
              example: "2026-11-26"
            booking_time:
              type: string
              example: "09:00-17:00"
            spaces_required:
              type: integer
              default: 1
              example: 1
    responses:
      201:
        description: Booking confirmed
      400:
        description: Validation error
      404:
        description: Support request or cooling centre not found
      409:
        description: Duplicate booking, centre closed or insufficient capacity
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Send a JSON object"}), 400

    for field in ("request_id", "centre_id", "booking_date", "booking_time"):
        if field not in data:
            return jsonify({"error": f"{field} is required"}), 400

    if not is_int(data["request_id"]) or not is_int(data["centre_id"]):
        return jsonify({"error": "request_id and centre_id must be integers"}), 400

    if not is_text(data["booking_time"]):
        return jsonify({"error": "booking_time must be text"}), 400

    try:
        parsed_date = date.fromisoformat(str(data["booking_date"]))
    except ValueError:
        return jsonify({"error": "booking_date must be YYYY-MM-DD"}), 400

    spaces = data.get("spaces_required", 1)
    if not is_int(spaces) or spaces < 1:
        return jsonify({"error": "spaces_required must be a positive integer"}), 400

    support_req = db.session.get(SupportRequest, data["request_id"])
    if support_req is None:
        return jsonify({"error": "Support request not found"}), 404
    existing = support_req.booking
    if existing is not None and existing.status == "Confirmed":
        return jsonify({"error": "Support request already has an active booking"}), 409

    centre = db.session.get(CoolingCentre, data["centre_id"])
    if centre is None:
        return jsonify({"error": "Cooling centre not found"}), 404

    booking_time = data["booking_time"].strip()
    problem = check_centre_can_take(centre, parsed_date, booking_time, spaces)
    if problem:
        return jsonify(problem[0]), problem[1]

    if existing is not None:
        # The request's earlier booking was cancelled: reuse that row
        # (request_id is unique, so a second row would be rejected).
        existing.centre_id = centre.centre_id
        existing.booking_date = parsed_date
        existing.booking_time = booking_time
        existing.spaces_required = spaces
        existing.status = "Confirmed"
        booking = existing
    else:
        booking = Booking(
            request_id=support_req.request_id,
            centre_id=centre.centre_id,
            booking_date=parsed_date,
            booking_time=booking_time,
            spaces_required=spaces,
            status="Confirmed",
        )
        db.session.add(booking)
    db.session.commit()
    return jsonify(serialize_booking(booking)), 201


@bookings_bp.patch("/<int:booking_id>")
def update_booking(booking_id):
    """Update a booking status (e.g., cancel a booking)
    ---
    tags:
      - Bookings
    parameters:
      - name: booking_id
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
              enum: ["Confirmed", "Cancelled"]
    responses:
      200:
        description: Booking updated
      400:
        description: Invalid status
      404:
        description: Booking not found
      409:
        description: Centre closed or full (when re-confirming a booking)
    """
    booking = db.session.get(Booking, booking_id)
    if booking is None:
        return jsonify({"error": "Booking not found"}), 404

    data = request.get_json(silent=True)
    if not isinstance(data, dict) or data.get("status") not in BOOKING_STATUSES:
        return (
            jsonify({"error": f"status must be one of {list(BOOKING_STATUSES)}"}),
            400,
        )

    if data["status"] == "Confirmed" and booking.status != "Confirmed":
        problem = check_centre_can_take(
            booking.cooling_centre,
            booking.booking_date,
            booking.booking_time,
            booking.spaces_required,
            exclude_booking_id=booking.booking_id,
        )
        if problem:
            return jsonify(problem[0]), problem[1]

    booking.status = data["status"]
    db.session.commit()
    return jsonify(serialize_booking(booking)), 200
