from datetime import date

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from config import BOOKING_STATUSES, TIME_SLOTS
from extensions import db
from models import Booking, CoolingCentre, SupportRequest
from services.audit_service import diff, record_changes, record_create
from services.booking_service import check_centre_can_take, resolve_time_slot
from services.validation import is_int
from views import serialize_booking

bookings_bp = Blueprint("bookings", __name__, url_prefix="/api/bookings")


def active_booking_error():
    return (
        jsonify({"error": "Support request already has an active booking"}),
        409,
    )


def commit_or_conflict(audit=None):
    """Commit, or roll back and return False if the database's
    one-confirmed-booking-per-request index rejects the change (e.g. two
    requests arriving at the same moment).

    `audit` is called after the change is flushed (so new rows have their
    IDs) and before the commit, so the change and its audit record are
    saved together or not at all."""
    try:
        db.session.flush()
        if audit is not None:
            audit()
        db.session.commit()
        return True
    except IntegrityError:
        db.session.rollback()
        return False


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
            - time_slot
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
            time_slot:
              type: string
              enum: ["morning", "afternoon", "all_day"]
              example: morning
              description: >-
                morning (09:00-13:00), afternoon (13:00-17:00) or all_day
                (uses a space in both halves). The labels "09:00-13:00",
                "13:00-17:00" and "09:00-17:00" are also accepted, as is the
                older field name booking_time.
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
        description: >-
          Duplicate booking, centre closed, centre not open during the
          time slot, or insufficient capacity
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Send a JSON object"}), 400

    for field in ("request_id", "centre_id", "booking_date"):
        if field not in data:
            return jsonify({"error": f"{field} is required"}), 400
    if "time_slot" not in data and "booking_time" not in data:
        return jsonify({"error": "time_slot is required"}), 400

    if not is_int(data["request_id"]) or not is_int(data["centre_id"]):
        return jsonify({"error": "request_id and centre_id must be integers"}), 400

    # booking_time is the older field name the Django dashboard still sends.
    time_slot = resolve_time_slot(data.get("time_slot", data.get("booking_time")))
    if time_slot is None:
        return (
            jsonify({"error": f"time_slot must be one of {list(TIME_SLOTS)}"}),
            400,
        )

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
    if support_req.active_booking is not None:
        return active_booking_error()

    centre = db.session.get(CoolingCentre, data["centre_id"])
    if centre is None:
        return jsonify({"error": "Cooling centre not found"}), 404

    problem = check_centre_can_take(centre, parsed_date, time_slot, spaces)
    if problem:
        return jsonify(problem[0]), problem[1]

    # Always a new row, so earlier (cancelled) bookings stay as history.
    booking = Booking(
        request_id=support_req.request_id,
        centre_id=centre.centre_id,
        booking_date=parsed_date,
        time_slot=time_slot,
        spaces_required=spaces,
        status="Confirmed",
    )
    db.session.add(booking)
    if not commit_or_conflict(
        audit=lambda: record_create(
            "booking", booking.booking_id, serialize_booking(booking)
        )
    ):
        return active_booking_error()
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
        description: Centre closed or full, or the request already has another active booking (when re-confirming)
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
        # The request may have been rebooked since this one was cancelled.
        if booking.support_request.active_booking is not None:
            return active_booking_error()
        problem = check_centre_can_take(
            booking.cooling_centre,
            booking.booking_date,
            booking.time_slot,
            booking.spaces_required,
            exclude_booking_id=booking.booking_id,
        )
        if problem:
            return jsonify(problem[0]), problem[1]

    action = "cancel" if data["status"] == "Cancelled" else "confirm"
    changes = diff(booking, {"status": data["status"]})
    booking.status = data["status"]
    if not commit_or_conflict(
        audit=lambda: record_changes("booking", booking_id, action, changes)
    ):
        return active_booking_error()
    return jsonify(serialize_booking(booking)), 200
