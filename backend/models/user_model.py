"""
User document helpers. MongoDB is schemaless; this module centralizes the
shape of a user document and serialization to JSON-safe dicts.
"""
from datetime import datetime, timezone

ROLES = ("student", "admin")
STATUSES = ("active", "inactive")


def new_user_doc(name, email, hashed_password, role="student", status="active"):
    return {
        "name": name,
        "email": email.lower().strip(),
        "password": hashed_password,
        "role": role,
        "status": status,
        "createdAt": datetime.now(timezone.utc),
    }


def serialize_user(user, include_email=True):
    if not user:
        return None
    data = {
        "id": str(user["_id"]),
        "name": user.get("name"),
        "role": user.get("role"),
        "status": user.get("status"),
        "createdAt": user.get("createdAt").isoformat() if user.get("createdAt") else None,
    }
    if include_email:
        data["email"] = user.get("email")
    return data
