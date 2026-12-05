"""
Expense document helpers.
"""
from datetime import datetime, timezone


def new_expense_doc(user_id, amount, category, description, date_str):
    return {
        "userId": str(user_id),
        "amount": float(amount),
        "category": category,
        "description": description or "",
        "date": date_str,
        "createdAt": datetime.now(timezone.utc),
    }


def serialize_expense(expense):
    if not expense:
        return None
    return {
        "id": str(expense["_id"]),
        "amount": expense.get("amount", 0),
        "category": expense.get("category"),
        "description": expense.get("description", ""),
        "date": expense.get("date"),
        "createdAt": expense.get("createdAt").isoformat() if expense.get("createdAt") else None,
    }
