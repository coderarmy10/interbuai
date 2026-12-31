"""Initialize the database and optionally add a disposable demo account."""
import argparse

from werkzeug.security import generate_password_hash

from app import create_app
from db import db

parser = argparse.ArgumentParser()
parser.add_argument("--sample", action="store_true", help="Create a local-only sample account")
args = parser.parse_args()
app = create_app()
with app.app_context():
    if args.sample:
        with db() as connection:
            connection.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?) ON CONFLICT(email) DO NOTHING",
                               ("Demo Student", "demo@example.test", generate_password_hash("LocalDemo123!")))
        print("Sample login: demo@example.test / LocalDemo123!")
    print("Database ready.")
