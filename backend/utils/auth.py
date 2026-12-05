"""
JWT authentication utilities and the @token_required decorator.
"""
from functools import wraps
from datetime import datetime, timedelta, timezone

import jwt
from flask import request, g
from werkzeug.security import generate_password_hash, check_password_hash

from config import config
from utils.database import get_db
from utils.responses import error_response
from utils.validators import to_object_id


def hash_password(plain_password):
    return generate_password_hash(plain_password)


def verify_password(hashed_password, plain_password):
    return check_password_hash(hashed_password, plain_password)


def generate_token(user_id, role):
    payload = {
        "user_id": str(user_id),
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=config.JWT_EXPIRY_HOURS),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)


def decode_token(token):
    try:
        return jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def _extract_token():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return None


def token_required(f):
    """Requires a valid JWT and an active user. Populates g.current_user."""

    @wraps(f)
    def decorated(*args, **kwargs):
        token = _extract_token()
        if not token:
            return error_response("Authentication token is required", 401)

        payload = decode_token(token)
        if not payload:
            return error_response("Invalid or expired token", 401)

        db = get_db()
        user_id = to_object_id(payload.get("user_id"))
        if not user_id:
            return error_response("Invalid token payload", 401)

        user = db.users.find_one({"_id": user_id})
        if not user:
            return error_response("User not found", 401)

        if user.get("status") != "active":
            return error_response("Account is inactive. Contact an administrator.", 401)

        g.current_user = user
        g.token_payload = payload
        return f(*args, **kwargs)

    return decorated


def admin_required(f):
    """Requires a valid JWT belonging to an active admin. Use after/with token_required."""

    @wraps(f)
    def decorated(*args, **kwargs):
        token = _extract_token()
        if not token:
            return error_response("Authentication token is required", 401)

        payload = decode_token(token)
        if not payload:
            return error_response("Invalid or expired token", 401)

        db = get_db()
        user_id = to_object_id(payload.get("user_id"))
        if not user_id:
            return error_response("Invalid token payload", 401)

        user = db.users.find_one({"_id": user_id})
        if not user:
            return error_response("User not found", 401)

        if user.get("status") != "active":
            return error_response("Account is inactive.", 401)

        if user.get("role") != "admin":
            return error_response("Admin access required", 403)

        g.current_user = user
        g.token_payload = payload
        return f(*args, **kwargs)

    return decorated
