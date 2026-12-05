"""
Stock (admin managed catalog) document helpers.
"""
from datetime import datetime, timezone

DEFAULT_STOCKS = [
    {"symbol": "RELIANCE", "company": "Reliance Industries Ltd", "exchange": "NSE",
     "sector": "Energy", "industry": "Oil & Gas"},
    {"symbol": "TCS", "company": "Tata Consultancy Services Ltd", "exchange": "NSE",
     "sector": "Technology", "industry": "IT Services"},
    {"symbol": "INFY", "company": "Infosys Ltd", "exchange": "NSE",
     "sector": "Technology", "industry": "IT Services"},
    {"symbol": "HDFCBANK", "company": "HDFC Bank Ltd", "exchange": "NSE",
     "sector": "Financial Services", "industry": "Private Bank"},
    {"symbol": "ICICIBANK", "company": "ICICI Bank Ltd", "exchange": "NSE",
     "sector": "Financial Services", "industry": "Private Bank"},
    {"symbol": "SBIN", "company": "State Bank of India", "exchange": "NSE",
     "sector": "Financial Services", "industry": "Public Bank"},
]


def new_stock_doc(symbol, company, exchange, sector, industry, status="active"):
    return {
        "symbol": symbol.upper().strip(),
        "company": company,
        "exchange": exchange,
        "sector": sector,
        "industry": industry,
        "status": status,
        "createdAt": datetime.now(timezone.utc),
    }


def serialize_stock(stock):
    if not stock:
        return None
    return {
        "id": str(stock["_id"]),
        "symbol": stock.get("symbol"),
        "company": stock.get("company"),
        "exchange": stock.get("exchange"),
        "sector": stock.get("sector"),
        "industry": stock.get("industry"),
        "status": stock.get("status", "active"),
    }
