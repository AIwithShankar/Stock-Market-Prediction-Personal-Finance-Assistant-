"""
Authentication routes: register, login, me, logout.
"""
from flask import Blueprint, request, g

from models.user_model import new_user_doc, serialize_user
from utils.auth import hash_password, verify_password, generate_token, token_required
from utils.database import get_db
from utils.responses import success_response, error_response
from utils.validators import is_valid_email, require_fields

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    payload = request.get_json(silent=True) or {}

    missing = require_fields(payload, ["name", "email", "password"])
    if missing:
        return error_response(f"Missing required fields: {', '.join(missing)}", 422)

    name = str(payload["name"]).strip()
    email = str(payload["email"]).strip().lower()
    password = str(payload["password"])

    if not is_valid_email(email):
        return error_response("Please provide a valid email address.", 422)
    if len(password) < 6:
        return error_response("Password must be at least 6 characters long.", 422)

    db = get_db()

    settings = db.system_settings.find_one({})
    if settings and settings.get("registrationEnabled") is False:
        return error_response("Registration is currently disabled by the administrator.", 403)

    if db.users.find_one({"email": email}):
        return error_response("An account with this email already exists.", 409)

    # Role is always forced to "student" on public registration, regardless of payload.
    doc = new_user_doc(name, email, hash_password(password), role="student", status="active")
    result = db.users.insert_one(doc)
    doc["_id"] = result.inserted_id

    token = generate_token(doc["_id"], "student")
    return success_response({"token": token, "user": serialize_user(doc)}, "Registration successful", 201)


@auth_bp.route("/login", methods=["POST"])
def login():
    payload = request.get_json(silent=True) or {}
    missing = require_fields(payload, ["email", "password"])
    if missing:
        return error_response(f"Missing required fields: {', '.join(missing)}", 422)

    email = str(payload["email"]).strip().lower()
    password = str(payload["password"])

    db = get_db()
    user = db.users.find_one({"email": email})
    if not user or not verify_password(user["password"], password):
        return error_response("Invalid email or password.", 401)

    if user.get("status") != "active":
        return error_response("Your account is inactive. Contact an administrator.", 401)

    token = generate_token(user["_id"], user["role"])
    return success_response({"token": token, "user": serialize_user(user)}, "Login successful")


@auth_bp.route("/me", methods=["GET"])
@token_required
def me():
    return success_response({"user": serialize_user(g.current_user)})


@auth_bp.route("/logout", methods=["POST"])
@token_required
def logout():
    # JWTs are stateless; logout is handled client-side by discarding the token.
    return success_response(None, "Logged out successfully")
