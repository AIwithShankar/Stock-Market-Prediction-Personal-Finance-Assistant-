"""
Virtual portfolio holding document helpers.
"""
from datetime import datetime, timezone


def new_holding_doc(user_id, symbol, quantity, buy_price, purchase_date):
    return {
        "userId": str(user_id),
        "symbol": symbol.upper().strip(),
        "quantity": float(quantity),
        "buyPrice": float(buy_price),
        "purchaseDate": purchase_date,
        "createdAt": datetime.now(timezone.utc),
    }


def serialize_holding(holding, include_user=False):
    if not holding:
        return None
    data = {
        "id": str(holding["_id"]),
        "symbol": holding.get("symbol"),
        "quantity": holding.get("quantity"),
        "buyPrice": holding.get("buyPrice"),
        "purchaseDate": holding.get("purchaseDate"),
    }
    if include_user:
        data["userId"] = holding.get("userId")
    return data
