"""
Bootstraps the first admin account from environment variables.

Usage (PowerShell):
    $env:ADMIN_NAME="System Admin"
    $env:ADMIN_EMAIL="admin@example.com"
    $env:ADMIN_PASSWORD="ChangeThisPassword123!"
    python backend/create_admin.py

Never hard-codes credentials. Never prints the password.
"""
import sys

from config import config
from models.user_model import new_user_doc, serialize_user
from utils.auth import hash_password
from utils.database import get_db
from utils.validators import is_valid_email


def main():
    name = config.ADMIN_NAME
    email = (config.ADMIN_EMAIL or "").strip().lower()
    password = config.ADMIN_PASSWORD

    if not email or not is_valid_email(email):
        print("ERROR: ADMIN_EMAIL environment variable is missing or invalid.")
        sys.exit(1)
    if not password or len(password) < 8:
        print("ERROR: ADMIN_PASSWORD must be set and at least 8 characters long.")
        sys.exit(1)

    db = get_db()
    existing = db.users.find_one({"email": email})

    if existing:
        if existing.get("role") != "admin":
            db.users.update_one({"_id": existing["_id"]}, {"$set": {"role": "admin", "status": "active"}})
            print(f"Existing user '{email}' promoted to admin.")
        else:
            print(f"Admin account '{email}' already exists. No changes made.")
        return

    doc = new_user_doc(name, email, hash_password(password), role="admin", status="active")
    result = db.users.insert_one(doc)
    doc["_id"] = result.inserted_id

    print("Admin account created successfully.")
    print(f"  Name:  {doc['name']}")
    print(f"  Email: {doc['email']}")
    print("  Password: (hidden)")


if __name__ == "__main__":
    main()
