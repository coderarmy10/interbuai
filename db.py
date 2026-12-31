"""SQLite connections and authentication model."""
import sqlite3
from pathlib import Path

from flask import current_app, g
from flask_login import UserMixin


class PostgresConnection:
    def __init__(self, url):
        import psycopg
        from psycopg.rows import dict_row
        self.connection = psycopg.connect(url, autocommit=True, row_factory=dict_row)
        self.transaction = None

    def execute(self, sql, params=()):
        if sql == "BEGIN IMMEDIATE":
            return None  # transaction already opened by the context manager
        return self.connection.execute(sql.replace("?", "%s"), params)

    def __enter__(self):
        self.transaction = self.connection.transaction()
        self.transaction.__enter__()
        return self

    def __exit__(self, *args):
        return self.transaction.__exit__(*args)

    def close(self):
        self.connection.close()


def integrity_errors():
    try:
        import psycopg
        return (sqlite3.IntegrityError, psycopg.IntegrityError)
    except ImportError:
        return (sqlite3.IntegrityError,)


def db():
    if "db" not in g:
        if current_app.config.get("DATABASE_URL"):
            g.db = PostgresConnection(current_app.config["DATABASE_URL"])
            return g.db
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    connection = db()
    if isinstance(connection, PostgresConnection):
        schema = Path(__file__).with_name("schema_postgres.sql").read_text(encoding="utf-8")
        with connection:
            connection.execute("SELECT pg_advisory_xact_lock(78123091)")
            for statement in schema.split(";"):
                if statement.strip():
                    connection.execute(statement)
    else:
        connection.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))


class User(UserMixin):
    def __init__(self, row):
        self.id = row["id"]
        self.name = row["name"]
        self.email = row["email"]
