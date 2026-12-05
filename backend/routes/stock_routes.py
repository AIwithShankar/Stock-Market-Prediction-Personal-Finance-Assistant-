"""
Stock market data routes. All calls go through services/stock_service.py so
provider-specific logic and API keys never reach the frontend.
"""
from flask import Blueprint, request

from services import stock_service
from utils.auth import token_required
from utils.database import get_db
from utils.responses import success_response, error_response

stock_bp = Blueprint("stock", __name__, url_prefix="/api")


def _active_symbols(db):
    active = list(db.stocks.find({"status": "active"}))
    if not active:
        return None  # no admin-managed catalog yet; fall back to full demo catalog
    return [s["symbol"] for s in active]


@stock_bp.route("/stocks/search", methods=["GET"])
@token_required
def search():
    query = request.args.get("q", "")
    db = get_db()
    results = stock_service.search_stocks(query, active_symbols=_active_symbols(db))
    return success_response({"results": results})


@stock_bp.route("/stocks/<symbol>", methods=["GET"])
@token_required
def quote(symbol):
    quote_data = stock_service.get_quote(symbol)
    profile = stock_service.get_company_profile(symbol)
    if quote_data["price"] is None:
        return error_response("No data available for this symbol.", 404)
    return success_response({"quote": quote_data, "profile": profile})


@stock_bp.route("/stocks/<symbol>/history", methods=["GET"])
@token_required
def history(symbol):
    interval = request.args.get("interval", "1D")
    range_ = request.args.get("range", "1M")
    data = stock_service.get_history(symbol, interval, range_)
    return success_response({"history": data})


@stock_bp.route("/stocks/<symbol>/news", methods=["GET"])
@token_required
def news(symbol):
    articles = stock_service.get_stock_news(symbol)
    return success_response({"news": articles})


@stock_bp.route("/market/status", methods=["GET"])
@token_required
def market_status():
    return success_response(stock_service.get_market_status())


@stock_bp.route("/market/indices", methods=["GET"])
@token_required
def market_indices():
    return success_response({"indices": stock_service.get_market_indices()})
