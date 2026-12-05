"""
Watchlist document helpers.
"""
from datetime import datetime, timezone


def new_watchlist_doc(user_id, symbol):
    return {
        "userId": str(user_id),
        "symbol": symbol.upper().strip(),
        "addedAt": datetime.now(timezone.utc),
    }


def serialize_watchlist_item(item, include_user=False):
    if not item:
        return None
    data = {
        "id": str(item["_id"]),
        "symbol": item.get("symbol"),
        "addedAt": item.get("addedAt").isoformat() if item.get("addedAt") else None,
    }
    if include_user:
        data["userId"] = item.get("userId")
    return data
