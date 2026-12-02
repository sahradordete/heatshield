"""Flask extensions, created here without an app so any module can import them
without circular imports. They are bound to the app in create_app()."""

import sqlite3

from flasgger import Swagger
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    """SQLite ignores FOREIGN KEY constraints unless this is switched on for
    every new connection. Other databases (e.g. PostgreSQL) always enforce
    them, so the listener only acts on SQLite connections."""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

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
