"""
Budget document helpers.
"""
from datetime import datetime, timezone

EXPENSE_CATEGORIES = (
    "Food", "Transport", "Education", "Entertainment",
    "Shopping", "Accommodation", "Subscriptions", "Other",
)


def new_budget_doc(user_id, monthly_income, monthly_budget):
    now = datetime.now(timezone.utc)
    return {
        "userId": str(user_id),
        "monthlyIncome": float(monthly_income),
        "monthlyBudget": float(monthly_budget),
        "createdAt": now,
        "updatedAt": now,
    }


def serialize_budget(budget):
    if not budget:
        return None
    return {
        "id": str(budget["_id"]),
        "userId": budget.get("userId"),
        "monthlyIncome": budget.get("monthlyIncome", 0),
        "monthlyBudget": budget.get("monthlyBudget", 0),
        "updatedAt": budget.get("updatedAt").isoformat() if budget.get("updatedAt") else None,
    }
