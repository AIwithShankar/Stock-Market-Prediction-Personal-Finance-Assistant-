"""
Budget routes: set/view monthly income + budget, category breakdown, warnings.
"""
from datetime import datetime, timezone

from flask import Blueprint, request, g

from models.budget_model import new_budget_doc, serialize_budget, EXPENSE_CATEGORIES
from services import financial_service, risk_service
from utils.auth import token_required
from utils.database import get_db
from utils.responses import success_response, error_response
from utils.validators import require_fields, is_positive_number

budget_bp = Blueprint("budget", __name__, url_prefix="/api/budget")


@budget_bp.route("", methods=["GET"])
@token_required
def get_budget():
    db = get_db()
    user_id = str(g.current_user["_id"])
    budget = db.budgets.find_one({"userId": user_id})

    month_prefix = datetime.now(timezone.utc).strftime("%Y-%m")
    expenses = list(db.expenses.find({"userId": user_id}))
    monthly_expenses = [e for e in expenses if str(e.get("date", "")).startswith(month_prefix)]

    category_breakdown = {}
    for cat in EXPENSE_CATEGORIES:
        category_breakdown[cat] = round(sum(e["amount"] for e in monthly_expenses if e["category"] == cat), 2)

    total_expenses = round(sum(e["amount"] for e in monthly_expenses), 2)
    monthly_income = budget.get("monthlyIncome", 0) if budget else 0
    monthly_budget = budget.get("monthlyBudget", 0) if budget else 0

    remaining = round(monthly_budget - total_expenses, 2)
    savings = round(max(0, monthly_income - total_expenses), 2)
    savings_percent = round((savings / monthly_income) * 100, 2) if monthly_income else 0
    utilization = round((total_expenses / monthly_budget) * 100, 2) if monthly_budget else 0

    warning = risk_service.budget_warning(utilization)

    return success_response({
        "budget": serialize_budget(budget),
        "totalIncome": monthly_income,
        "totalExpenses": total_expenses,
        "remainingBalance": remaining,
        "savings": savings,
        "savingsPercent": savings_percent,
        "budgetUtilization": utilization,
        "categoryBreakdown": category_breakdown,
        "warning": warning,
    })


@budget_bp.route("", methods=["POST", "PUT"])
@token_required
def set_budget():
    payload = request.get_json(silent=True) or {}
    missing = require_fields(payload, ["monthlyIncome", "monthlyBudget"])
    if missing:
        return error_response(f"Missing required fields: {', '.join(missing)}", 422)

    if not is_positive_number(payload["monthlyIncome"]) or not is_positive_number(payload["monthlyBudget"]):
        return error_response("Income and budget must be positive numbers.", 422)

    db = get_db()
    user_id = str(g.current_user["_id"])

    existing = db.budgets.find_one({"userId": user_id})
    if existing:
        db.budgets.update_one(
            {"userId": user_id},
            {"$set": {
                "monthlyIncome": float(payload["monthlyIncome"]),
                "monthlyBudget": float(payload["monthlyBudget"]),
                "updatedAt": datetime.now(timezone.utc),
            }},
        )
    else:
        doc = new_budget_doc(user_id, payload["monthlyIncome"], payload["monthlyBudget"])
        db.budgets.insert_one(doc)

    updated = db.budgets.find_one({"userId": user_id})
    return success_response({"budget": serialize_budget(updated)}, "Budget saved successfully")
