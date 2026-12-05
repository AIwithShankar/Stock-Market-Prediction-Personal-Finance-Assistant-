"""
Income document helpers.
"""
from datetime import datetime, timezone

INCOME_SOURCES = ("Allowance", "Part-time income", "Scholarship", "Other")


def new_income_doc(user_id, amount, source, description, date_str):
    return {
        "userId": str(user_id),
        "amount": float(amount),
        "source": source,
        "description": description or "",
        "date": date_str,
        "createdAt": datetime.now(timezone.utc),
    }


def serialize_income(income):
    if not income:
        return None
    return {
        "id": str(income["_id"]),
        "amount": income.get("amount", 0),
        "source": income.get("source"),
        "description": income.get("description", ""),
        "date": income.get("date"),
        "createdAt": income.get("createdAt").isoformat() if income.get("createdAt") else None,
    }
