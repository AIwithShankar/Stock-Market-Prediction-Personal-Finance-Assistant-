"""
Expense routes: full CRUD, scoped strictly to the authenticated student.
"""
from flask import Blueprint, request, g

from models.budget_model import EXPENSE_CATEGORIES
from models.expense_model import new_expense_doc, serialize_expense
from utils.auth import token_required
from utils.database import get_db
from utils.responses import success_response, error_response
from utils.validators import require_fields, is_positive_number, to_object_id

expense_bp = Blueprint("expense", __name__, url_prefix="/api/expenses")


@expense_bp.route("", methods=["GET"])
@token_required
def list_expenses():
    db = get_db()
    user_id = str(g.current_user["_id"])
    items = list(db.expenses.find({"userId": user_id}).sort("date", -1))
    return success_response({"expenses": [serialize_expense(e) for e in items], "categories": EXPENSE_CATEGORIES})


@expense_bp.route("", methods=["POST"])
@token_required
def create_expense():
    payload = request.get_json(silent=True) or {}
    missing = require_fields(payload, ["amount", "category", "date"])
    if missing:
        return error_response(f"Missing required fields: {', '.join(missing)}", 422)

    if not is_positive_number(payload["amount"]):
        return error_response("Amount must be a positive number.", 422)

    category = payload["category"] if payload["category"] in EXPENSE_CATEGORIES else "Other"

    db = get_db()
    doc = new_expense_doc(
        g.current_user["_id"], payload["amount"], category,
        payload.get("description", ""), payload["date"],
    )
    result = db.expenses.insert_one(doc)
    doc["_id"] = result.inserted_id
    return success_response({"expense": serialize_expense(doc)}, "Expense added successfully", 201)


@expense_bp.route("/<expense_id>", methods=["PUT"])
@token_required
def update_expense(expense_id):
    obj_id = to_object_id(expense_id)
    if not obj_id:
        return error_response("Invalid expense id.", 422)

    db = get_db()
    user_id = str(g.current_user["_id"])
    existing = db.expenses.find_one({"_id": obj_id, "userId": user_id})
    if not existing:
        return error_response("Expense not found.", 404)

    payload = request.get_json(silent=True) or {}
    updates = {}
    if "amount" in payload:
        if not is_positive_number(payload["amount"]):
            return error_response("Amount must be a positive number.", 422)
        updates["amount"] = float(payload["amount"])
    if "category" in payload:
        updates["category"] = payload["category"] if payload["category"] in EXPENSE_CATEGORIES else "Other"
    if "description" in payload:
        updates["description"] = payload["description"]
    if "date" in payload:
        updates["date"] = payload["date"]

    if updates:
        db.expenses.update_one({"_id": obj_id}, {"$set": updates})

    updated = db.expenses.find_one({"_id": obj_id})
    return success_response({"expense": serialize_expense(updated)}, "Expense updated successfully")


@expense_bp.route("/<expense_id>", methods=["DELETE"])
@token_required
def delete_expense(expense_id):
    obj_id = to_object_id(expense_id)
    if not obj_id:
        return error_response("Invalid expense id.", 422)

    db = get_db()
    user_id = str(g.current_user["_id"])
    result = db.expenses.delete_one({"_id": obj_id, "userId": user_id})
    if result.deleted_count == 0:
        return error_response("Expense not found.", 404)

    return success_response(None, "Expense deleted successfully")
