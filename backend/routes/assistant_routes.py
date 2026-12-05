"""
Rule-based financial education assistant route.
"""
from flask import Blueprint, request, g

from services import financial_service
from utils.auth import token_required
from utils.database import get_db
from utils.responses import success_response

assistant_bp = Blueprint("assistant", __name__, url_prefix="/api/assistant")


@assistant_bp.route("", methods=["POST"])
@token_required
def ask_assistant():
    payload = request.get_json(silent=True) or {}
    message = payload.get("message", "")

    db = get_db()
    user_id = g.current_user["_id"]
    summary = financial_service.compute_dashboard_summary(db, user_id)

    context = {
        "available_balance": summary["availableBalance"],
        "income": summary["monthlyIncome"],
        "expenses": summary["totalExpenses"],
        "savings": summary["savings"],
        "budget_utilization": summary["budgetUtilization"],
    }

    reply = financial_service.answer(message, context)
    return success_response({"reply": reply})
