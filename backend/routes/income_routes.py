"""
Income routes: log allowance, part-time income, scholarship, other.
"""
from flask import Blueprint, request, g

from models.income_model import new_income_doc, serialize_income, INCOME_SOURCES
from utils.auth import token_required
from utils.database import get_db
from utils.responses import success_response, error_response
from utils.validators import require_fields, is_positive_number

income_bp = Blueprint("income", __name__, url_prefix="/api/income")


@income_bp.route("", methods=["GET"])
@token_required
def list_income():
    db = get_db()
    user_id = str(g.current_user["_id"])
    items = list(db.income.find({"userId": user_id}).sort("date", -1))
    return success_response({"income": [serialize_income(i) for i in items]})


@income_bp.route("", methods=["POST"])
@token_required
def add_income():
    payload = request.get_json(silent=True) or {}
    missing = require_fields(payload, ["amount", "source", "date"])
    if missing:
        return error_response(f"Missing required fields: {', '.join(missing)}", 422)

    if not is_positive_number(payload["amount"]):
        return error_response("Amount must be a positive number.", 422)

    source = payload["source"] if payload["source"] in INCOME_SOURCES else "Other"

    db = get_db()
    doc = new_income_doc(
        g.current_user["_id"], payload["amount"], source,
        payload.get("description", ""), payload["date"],
    )
    result = db.income.insert_one(doc)
    doc["_id"] = result.inserted_id
    return success_response({"income": serialize_income(doc)}, "Income added successfully", 201)
