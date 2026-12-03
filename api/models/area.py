from sqlalchemy import event

from config import AREAS
from extensions import db
from models.constraints import not_blank


class Area(db.Model):
    """Lookup table of the areas HeatShield serves. Support requests and
    cooling centres point here by foreign key, so an area is stored once and
    "Bolton", "bolton" and "Bolton " can no longer become different areas."""

    __tablename__ = "area"

    area_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False, unique=True)

    __table_args__ = (not_blank("name", "ck_area_name_not_blank"),)

    @classmethod
    def find_by_name(cls, name):
        """Case- and space-insensitive lookup: " bolton" finds "Bolton"."""
        if not isinstance(name, str) or not name.strip():
            return None
        return db.session.scalar(
            db.select(cls).where(db.func.lower(cls.name) == name.strip().lower())
        )


@event.listens_for(Area.__table__, "after_create")
def _insert_areas(table, connection, **kwargs):
    """Areas are reference data, not user data: add them as soon as the table
    is created, so every database (including test ones) has them."""
    connection.execute(table.insert(), [{"name": name} for name in AREAS])
