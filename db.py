"""SQLite connections and authentication model."""
import sqlite3
from pathlib import Path

from flask import current_app, g
from flask_login import UserMixin


def db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    db().executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))


class User(UserMixin):
    def __init__(self, row):
        self.id = row["id"]
        self.name = row["name"]
        self.email = row["email"]
