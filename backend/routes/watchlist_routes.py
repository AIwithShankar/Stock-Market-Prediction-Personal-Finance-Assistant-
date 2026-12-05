"""
Watchlist routes.
"""
from pymongo.errors import DuplicateKeyError
from flask import Blueprint, request, g

from models.watchlist_model import new_watchlist_doc, serialize_watchlist_item
from services import stock_service, prediction_service
from utils.auth import token_required
from utils.database import get_db
from utils.responses import success_response, error_response
from utils.validators import require_fields

watchlist_bp = Blueprint("watchlist", __name__, url_prefix="/api/watchlist")


@watchlist_bp.route("", methods=["GET"])
@token_required
def list_watchlist():
    db = get_db()
    user_id = str(g.current_user["_id"])
    items = list(db.watchlists.find({"userId": user_id}).sort("addedAt", -1))

    enriched = []
    for item in items:
        quote = stock_service.get_quote(item["symbol"])
        prediction, _ = prediction_service.generate_prediction(item["symbol"], 7)
        entry = serialize_watchlist_item(item)
        entry["price"] = quote["price"]
        entry["change"] = quote["change"]
        entry["changePercent"] = quote["changePercent"]
        entry["dataSource"] = quote["dataSource"]
        entry["prediction"] = {
            "direction": prediction["direction"],
            "riskLevel": prediction["risk_level"],
        } if prediction else None
        enriched.append(entry)

    return success_response({"watchlist": enriched})


@watchlist_bp.route("", methods=["POST"])
@token_required
def add_to_watchlist():
    payload = request.get_json(silent=True) or {}
    missing = require_fields(payload, ["symbol"])
    if missing:
        return error_response(f"Missing required fields: {', '.join(missing)}", 422)

    db = get_db()
    doc = new_watchlist_doc(g.current_user["_id"], payload["symbol"])
    try:
        db.watchlists.insert_one(doc)
    except DuplicateKeyError:
        return error_response("This stock is already in your watchlist.", 409)

    return success_response({"watchlist": serialize_watchlist_item(doc)}, "Added to watchlist", 201)


@watchlist_bp.route("/<symbol>", methods=["DELETE"])
@token_required
def remove_from_watchlist(symbol):
    db = get_db()
    user_id = str(g.current_user["_id"])
    result = db.watchlists.delete_one({"userId": user_id, "symbol": symbol.upper().strip()})
    if result.deleted_count == 0:
        return error_response("Watchlist entry not found.", 404)

    return success_response(None, "Removed from watchlist")
