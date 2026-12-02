"""Controller layer: one Flask Blueprint per resource. Controllers read the
HTTP request, validate it, use the models/services, and return a view."""

from controllers.area_controller import areas_bp
from controllers.audit_controller import audit_bp
from controllers.booking_controller import bookings_bp
from controllers.centre_controller import centres_bp
from controllers.health_controller import health_bp
from controllers.request_controller import requests_bp


def register_blueprints(app):
    for blueprint in (
        health_bp,
        areas_bp,
        requests_bp,
        centres_bp,
        bookings_bp,
        audit_bp,
    ):
        app.register_blueprint(blueprint)
