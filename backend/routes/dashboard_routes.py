"""
Student dashboard: aggregated financial summary + market overview.
"""
from flask import Blueprint, g

from services import stock_service, financial_service
from utils.auth import token_required
from utils.database import get_db
from utils.responses import success_response

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")

POPULAR_SYMBOLS = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN"]


@dashboard_bp.route("", methods=["GET"])
@token_required
def dashboard():
    db = get_db()
    user_id = g.current_user["_id"]

    summary = financial_service.compute_dashboard_summary(db, user_id, stock_service)

    market_overview = []
    for symbol in POPULAR_SYMBOLS:
        quote = stock_service.get_quote(symbol)
        market_overview.append({
            "symbol": symbol,
            "price": quote["price"],
            "change": quote["change"],
            "changePercent": quote["changePercent"],
            "dataSource": quote["dataSource"],
        })

    market_status = stock_service.get_market_status()

    return success_response({
        "summary": summary,
        "marketOverview": market_overview,
        "marketStatus": market_status,
    })
