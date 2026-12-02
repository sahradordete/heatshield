"""Flask extensions, created here without an app so any module can import them
without circular imports. They are bound to the app in create_app()."""

from flasgger import Swagger
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

swagger_config = {
    "headers": [],
    "specs": [
        {
            "endpoint": "apispec",
            "route": "/apispec.json",
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/apidocs",
}

swagger_template = {
    "info": {
        "title": "Heat Shield REST API",
        "description": "API for managing Support Requests, Cooling Centres, and Bookings.",
        "version": "2.0.0",
    }
}

swagger = Swagger(config=swagger_config, template=swagger_template)
