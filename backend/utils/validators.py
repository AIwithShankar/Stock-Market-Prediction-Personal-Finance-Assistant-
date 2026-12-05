"""
Small validation helpers used across routes.
"""
import re
from bson import ObjectId
from bson.errors import InvalidId

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email(email):
    return bool(email) and bool(EMAIL_REGEX.match(email))


def is_valid_object_id(value):
    try:
        ObjectId(str(value))
        return True
    except (InvalidId, TypeError):
        return False


def to_object_id(value):
    try:
        return ObjectId(str(value))
    except (InvalidId, TypeError):
        return None


def require_fields(payload, fields):
    """Return a list of missing/empty field names."""
    missing = []
    if not isinstance(payload, dict):
        return list(fields)
    for field in fields:
        if payload.get(field) in (None, "", []):
            missing.append(field)
    return missing


def is_positive_number(value):
    try:
        return float(value) >= 0
    except (TypeError, ValueError):
        return False
