"""Heat Shield REST API – entry point.

Structure (MVC):
- models/       SQLAlchemy tables                      (Model)
- views/        JSON serializers sent to the frontend  (View)
- controllers/  Flask Blueprints, one per resource     (Controller)
- services/     shared business rules (capacity, validation)

Run with:  python app.py   ->  http://localhost:5000/apidocs
"""

import os

from flask import Flask

from config import Config
from controllers import register_blueprints
from errors import register_error_handlers
from extensions import db, swagger
from seed import seed_centres


def create_app(test_config=None):
    """Application factory. Pass a dict (e.g. an in-memory database URI)
    to override settings in tests."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    swagger.init_app(app)

    register_blueprints(app)
    register_error_handlers(app)
    return app


def init_db(app):
    """Create tables and add the seed cooling centres if empty."""
    with app.app_context():
        db.create_all()
        seed_centres()


# Module-level app so `from app import app, db` and `flask --app app run` still work.
app = create_app()


if __name__ == "__main__":
    init_db(app)
    app.run(debug=True, host=os.environ.get("FLASK_HOST", "127.0.0.1"), port=5000)
