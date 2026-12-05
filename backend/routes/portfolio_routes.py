"""
Virtual portfolio routes. NO real trades are ever executed here.
"""
from flask import Blueprint, request, g

from models.portfolio_model import new_holding_doc, serialize_holding
from services import stock_service, risk_service, financial_service
from utils.auth import token_required
from utils.database import get_db
from utils.responses import success_response, error_response
from utils.validators import require_fields, is_positive_number, to_object_id

portfolio_bp = Blueprint("portfolio", __name__, url_prefix="/api/portfolio")


def _enrich_holding(holding):
    quote = stock_service.get_quote(holding["symbol"])
    investment_value = round(holding["quantity"] * holding["buyPrice"], 2)
    data = serialize_holding(holding)
    data["investmentValue"] = investment_value

    if quote["price"] is None:
        data["currentPrice"] = None
        data["currentValue"] = None
        data["profitLoss"] = None
        data["returnPercent"] = None
        data["dataSource"] = quote["dataSource"]
    else:
        current_value = round(holding["quantity"] * quote["price"], 2)
        profit_loss = round(current_value - investment_value, 2)
        return_percent = round((profit_loss / investment_value) * 100, 2) if investment_value else 0
        data["currentPrice"] = quote["price"]
        data["currentValue"] = current_value
        data["profitLoss"] = profit_loss
        data["returnPercent"] = return_percent
        data["dataSource"] = quote["dataSource"]

    return data


@portfolio_bp.route("", methods=["GET"])
@token_required
def list_portfolio():
    db = get_db()
    user_id = str(g.current_user["_id"])
    holdings = list(db.portfolios.find({"userId": user_id}))
    enriched = [_enrich_holding(h) for h in holdings]

    total_value = sum(h["currentValue"] for h in enriched if h["currentValue"] is not None)
    total_investment = sum(h["investmentValue"] for h in enriched)
    total_pl = sum(h["profitLoss"] for h in enriched if h["profitLoss"] is not None)

    settings = db.system_settings.find_one({}) or {}
    concentration_threshold = settings.get("portfolioConcentrationThreshold", 60)

    concentration_warnings = []
    for h in enriched:
        if h["currentValue"] is not None and total_value > 0:
            check = risk_service.concentration_check(h["currentValue"], total_value, concentration_threshold)
            if check["warning"]:
                concentration_warnings.append({"symbol": h["symbol"], **check})

    return success_response({
        "holdings": enriched,
        "totalInvestment": round(total_investment, 2),
        "totalCurrentValue": round(total_value, 2),
        "totalProfitLoss": round(total_pl, 2),
        "concentrationWarnings": concentration_warnings,
    })


@portfolio_bp.route("", methods=["POST"])
@token_required
def add_holding():
    payload = request.get_json(silent=True) or {}
    missing = require_fields(payload, ["symbol", "quantity", "buyPrice", "purchaseDate"])
    if missing:
        return error_response(f"Missing required fields: {', '.join(missing)}", 422)

    if not is_positive_number(payload["quantity"]) or not is_positive_number(payload["buyPrice"]):
        return error_response("Quantity and buy price must be positive numbers.", 422)

    db = get_db()
    user_id = g.current_user["_id"]

    investment_amount = float(payload["quantity"]) * float(payload["buyPrice"])

    settings = db.system_settings.find_one({}) or {}
    affordability_threshold = settings.get("affordabilityThreshold", 70)

    summary = financial_service.compute_dashboard_summary(db, user_id, stock_service)
    affordability = risk_service.affordability_check(
        investment_amount, summary["availableBalance"], affordability_threshold
    )

    if affordability["warning"] and not payload.get("acknowledgeWarning"):
        return success_response({
            "requiresAcknowledgement": True,
            "affordability": affordability,
        }, "Affordability warning: please review and confirm.", 200)

    doc = new_holding_doc(user_id, payload["symbol"], payload["quantity"], payload["buyPrice"], payload["purchaseDate"])
    result = db.portfolios.insert_one(doc)
    doc["_id"] = result.inserted_id

    return success_response({
        "holding": serialize_holding(doc),
        "affordability": affordability,
    }, "Added to virtual portfolio", 201)


@portfolio_bp.route("/<holding_id>", methods=["DELETE"])
@token_required
def delete_holding(holding_id):
    obj_id = to_object_id(holding_id)
    if not obj_id:
        return error_response("Invalid holding id.", 422)

    db = get_db()
    user_id = str(g.current_user["_id"])
    result = db.portfolios.delete_one({"_id": obj_id, "userId": user_id})
    if result.deleted_count == 0:
        return error_response("Holding not found.", 404)

    return success_response(None, "Removed from virtual portfolio")
