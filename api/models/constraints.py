"""Helpers that turn Python rules into database CHECK constraints.

The allowed values come from config.py, the same constants the controllers
validate against, so each list is defined in one place only.
"""

from extensions import db


def one_of(column, allowed, name):
    """CHECK (column IN ('a', 'b', ...))."""
    values = ", ".join("'" + value.replace("'", "''") + "'" for value in allowed)
    return db.CheckConstraint(f"{column} IN ({values})", name=name)


def not_blank(column, name):
    """CHECK that a text column is not empty or only spaces."""
    return db.CheckConstraint(f"length(trim({column})) > 0", name=name)
