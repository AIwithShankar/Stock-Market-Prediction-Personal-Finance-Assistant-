"""
Stock market data service.

Provides a single abstraction (search_stocks, get_quote, get_history,
get_company_profile, get_market_status, get_market_indices, get_stock_news)
used by the rest of the application. Provider-specific code is isolated here
so a real market data API can be plugged in later without touching routes.

Data fallback chain (never silently mislabeled):

    LIVE DATA -> CACHED DATA -> DEMO DATA -> DATA UNAVAILABLE

If STOCK_API_PROVIDER / STOCK_API_KEY / STOCK_API_BASE_URL are not configured
in the environment, the service runs entirely on DEMO DATA derived from
data/sample_stock_data.csv (clearly labelled as such everywhere it is used).
"""
import os
import random
import threading
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests

from config import config

IST = timezone(timedelta(hours=5, minutes=30))

CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "sample_stock_data.csv")

QUOTE_TTL_SECONDS = 20
HISTORY_TTL_SECONDS = 300
PROFILE_TTL_SECONDS = 3600 * 6
NEWS_TTL_SECONDS = 300

_lock = threading.Lock()
_cache = {}  # key -> {"data": ..., "expires": datetime, "fetched_at": datetime}

_demo_data = None  # dict symbol -> DataFrame sorted by date
_demo_state = {}  # symbol -> {"price": float, "updated": datetime}

INDEX_BASE_VALUES = {
    "NIFTY 50": 24800.0,
    "SENSEX": 81500.0,
    "NIFTY BANK": 51200.0,
}


def _load_demo_data():
    global _demo_data
    if _demo_data is not None:
        return _demo_data
    df = pd.read_csv(os.path.abspath(CSV_PATH))
    df["date"] = pd.to_datetime(df["date"])
    grouped = {}
    for symbol, group in df.groupby("symbol"):
        grouped[symbol.upper()] = group.sort_values("date").reset_index(drop=True)
    _demo_data = grouped
    return _demo_data


def _cache_get(key):
    entry = _cache.get(key)
    if not entry:
        return None
    if datetime.now(timezone.utc) > entry["expires"]:
        return None
    return entry


def _cache_set(key, data, ttl_seconds):
    _cache[key] = {
        "data": data,
        "expires": datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds),
        "fetched_at": datetime.now(timezone.utc),
    }


def _now_ist_str():
    return datetime.now(IST).strftime("%d/%m/%Y %H:%M:%S IST")


def is_provider_configured():
    return config.HAS_STOCK_PROVIDER


def _demo_simulated_price(symbol):
    """Return a deterministic-ish 'live-like' demo price that only moves once per QUOTE_TTL window."""
    data = _load_demo_data()
    if symbol not in data:
        return None

    with _lock:
        state = _demo_state.get(symbol)
        last_close = float(data[symbol].iloc[-1]["close"])
        now = datetime.now(timezone.utc)

        if state and (now - state["updated"]).total_seconds() < QUOTE_TTL_SECONDS:
            return state["price"], state["updated"]

        base = state["price"] if state else last_close
        # Small simulated intraday jitter, seeded loosely so demo data looks alive but stable.
        jitter = random.uniform(-0.004, 0.004)
        new_price = round(base * (1 + jitter), 2)
        _demo_state[symbol] = {"price": new_price, "updated": now}
        return new_price, now


def search_stocks(query, active_symbols=None):
    """Search demo/catalog stocks by symbol or company name."""
    data = _load_demo_data()
    query = (query or "").strip().upper()
    results = []
    from models.stock_model import DEFAULT_STOCKS
    catalog = {s["symbol"]: s for s in DEFAULT_STOCKS}

    symbols = active_symbols if active_symbols is not None else list(data.keys())

    for symbol in symbols:
        info = catalog.get(symbol, {"symbol": symbol, "company": symbol, "exchange": "NSE",
                                     "sector": "N/A", "industry": "N/A"})
        if query and query not in symbol and query not in info["company"].upper():
            continue
        quote = get_quote(symbol)
        results.append({
            "symbol": symbol,
            "company": info["company"],
            "exchange": info.get("exchange", "NSE"),
            "price": quote["price"],
            "change": quote["change"],
            "changePercent": quote["changePercent"],
            "marketStatus": quote["marketStatus"],
            "dataSource": quote["dataSource"],
        })
    return results


def _fetch_live_quote(symbol):
    """Attempt to fetch a real quote from the configured provider. Returns None on failure."""
    if not is_provider_configured():
        return None
    try:
        if config.STOCK_API_PROVIDER == "twelvedata":
            resp = requests.get(
                f"{config.STOCK_API_BASE_URL}/quote",
                params={"symbol": symbol, "apikey": config.STOCK_API_KEY},
                timeout=5,
            )
            if resp.status_code != 200:
                return None
            payload = resp.json()
            if payload.get("code") or "close" not in payload:
                return None
            return {
                "price": float(payload["close"]),
                "change": float(payload.get("change", 0)),
                "changePercent": float(payload.get("percent_change", 0)),
                "open": float(payload.get("open", 0)) if payload.get("open") else None,
                "high": float(payload.get("high", 0)) if payload.get("high") else None,
                "low": float(payload.get("low", 0)) if payload.get("low") else None,
                "previousClose": float(payload.get("previous_close", 0)) if payload.get("previous_close") else None,
                "volume": int(payload.get("volume", 0)) if payload.get("volume") else None,
            }
    except (requests.RequestException, ValueError, KeyError):
        return None
    return None


def get_quote(symbol):
    symbol = symbol.upper().strip()
    cache_key = f"quote:{symbol}"

    live = _fetch_live_quote(symbol)
    if live:
        result = {
            "symbol": symbol,
            "price": live["price"],
            "change": live["change"],
            "changePercent": live["changePercent"],
            "open": live.get("open"),
            "high": live.get("high"),
            "low": live.get("low"),
            "previousClose": live.get("previousClose"),
            "volume": live.get("volume"),
            "dataSource": "LIVE",
            "marketStatus": get_market_status()["status"],
            "lastUpdated": _now_ist_str(),
        }
        _cache_set(cache_key, result, QUOTE_TTL_SECONDS)
        return result

    cached = _cache_get(cache_key)
    if cached and cached["data"]["dataSource"] == "LIVE":
        age = int((datetime.now(timezone.utc) - cached["fetched_at"]).total_seconds())
        data = dict(cached["data"])
        data["dataSource"] = "CACHED"
        data["cacheAgeSeconds"] = age
        return data

    data = _load_demo_data()
    if symbol not in data:
        return {
            "symbol": symbol, "price": None, "change": None, "changePercent": None,
            "open": None, "high": None, "low": None, "previousClose": None, "volume": None,
            "dataSource": "UNAVAILABLE", "marketStatus": get_market_status()["status"],
            "lastUpdated": _now_ist_str(),
        }

    df = data[symbol]
    previous_close = float(df.iloc[-1]["close"])
    sim_price, updated_at = _demo_simulated_price(symbol)
    change = round(sim_price - previous_close, 2)
    change_percent = round((change / previous_close) * 100, 2) if previous_close else 0

    today_row = df.iloc[-1]
    result = {
        "symbol": symbol,
        "price": sim_price,
        "change": change,
        "changePercent": change_percent,
        "open": float(today_row["open"]),
        "high": max(float(today_row["high"]), sim_price),
        "low": min(float(today_row["low"]), sim_price),
        "previousClose": previous_close,
        "volume": int(today_row["volume"]),
        "dataSource": "DEMO",
        "marketStatus": get_market_status()["status"],
        "lastUpdated": _now_ist_str(),
    }
    return result


def get_history(symbol, interval="1D", range_="1M"):
    symbol = symbol.upper().strip()
    data = _load_demo_data()
    if symbol not in data:
        return {"symbol": symbol, "dataSource": "UNAVAILABLE", "candles": []}

    df = data[symbol]

    range_days = {
        "1D": 1, "5D": 5, "1M": 22, "6M": 132, "1Y": 264, "5Y": 1320,
    }.get(range_.upper(), 22)

    if range_.upper() == "1D":
        # Synthesize an intraday-like curve from the latest daily candle since the
        # demo dataset only contains daily data. Clearly labelled as DEMO.
        last = df.iloc[-1]
        quote = get_quote(symbol)
        points = 26  # every 15 min across a 6.5h session
        start_price = float(last["open"])
        end_price = quote["price"] or float(last["close"])
        candles = []
        base_time = datetime.now(IST).replace(hour=9, minute=15, second=0, microsecond=0)
        for i in range(points):
            t = base_time + timedelta(minutes=15 * i)
            progress = i / (points - 1)
            price = start_price + (end_price - start_price) * progress
            price += random.uniform(-1, 1) * (start_price * 0.001)
            candles.append({"time": t.strftime("%H:%M"), "close": round(price, 2)})
        return {"symbol": symbol, "dataSource": "DEMO", "interval": "15min", "range": "1D", "candles": candles}

    sliced = df.tail(range_days)
    candles = [
        {
            "date": row["date"].strftime("%Y-%m-%d"),
            "open": float(row["open"]), "high": float(row["high"]),
            "low": float(row["low"]), "close": float(row["close"]),
            "volume": int(row["volume"]),
        }
        for _, row in sliced.iterrows()
    ]
    return {"symbol": symbol, "dataSource": "DEMO", "interval": "1D", "range": range_.upper(), "candles": candles}


def get_company_profile(symbol):
    symbol = symbol.upper().strip()
    cache_key = f"profile:{symbol}"
    cached = _cache_get(cache_key)
    if cached:
        return cached["data"]

    from models.stock_model import DEFAULT_STOCKS
    catalog = {s["symbol"]: s for s in DEFAULT_STOCKS}
    info = catalog.get(symbol)

    data = _load_demo_data()
    if symbol not in data:
        profile = {"symbol": symbol, "dataSource": "UNAVAILABLE"}
        return profile

    df = data[symbol]
    window_1y = df.tail(264)
    profile = {
        "symbol": symbol,
        "company": info["company"] if info else symbol,
        "sector": info["sector"] if info else "N/A",
        "industry": info["industry"] if info else "N/A",
        "weekHigh52": round(float(window_1y["high"].max()), 2),
        "weekLow52": round(float(window_1y["low"].min()), 2),
        "avgVolume": int(window_1y["volume"].mean()),
        "marketCap": "N/A",
        "peRatio": "N/A",
        "eps": "N/A",
        "dividendYield": "N/A",
        "beta": "N/A",
        "dataSource": "DEMO",
    }
    _cache_set(cache_key, profile, PROFILE_TTL_SECONDS)
    return profile


def get_market_status():
    now_ist = datetime.now(IST)
    if now_ist.weekday() >= 5:
        return {"status": "CLOSED", "label": "🔴 MARKET CLOSED", "asOf": _now_ist_str()}

    t = now_ist.time()
    from datetime import time as dtime
    if dtime(9, 0) <= t < dtime(9, 15):
        return {"status": "PRE_MARKET", "label": "🟡 PRE-MARKET", "asOf": _now_ist_str()}
    if dtime(9, 15) <= t <= dtime(15, 30):
        return {"status": "OPEN", "label": "🟢 MARKET OPEN", "asOf": _now_ist_str()}
    if dtime(15, 30) < t <= dtime(16, 0):
        return {"status": "AFTER_MARKET", "label": "🟡 AFTER-MARKET", "asOf": _now_ist_str()}
    return {"status": "CLOSED", "label": "🔴 MARKET CLOSED", "asOf": _now_ist_str()}


def get_market_indices():
    results = []
    now = datetime.now(timezone.utc)
    for name, base in INDEX_BASE_VALUES.items():
        key = f"index:{name}"
        with _lock:
            state = _demo_state.get(key)
            if state and (now - state["updated"]).total_seconds() < QUOTE_TTL_SECONDS:
                value = state["price"]
            else:
                prev = state["price"] if state else base
                jitter = random.uniform(-0.003, 0.003)
                value = round(prev * (1 + jitter), 2)
                _demo_state[key] = {"price": value, "updated": now}
        change = round(value - base, 2)
        change_pct = round((change / base) * 100, 2)
        results.append({
            "name": name, "value": value, "change": change, "changePercent": change_pct,
            "dataSource": "DEMO",
        })
    return results


def get_stock_news(symbol):
    """No news provider is configured for this deployment, so an empty list is
    returned and the frontend hides the news section. Never fabricate news."""
    return []


def get_history_dataframe(symbol):
    """Public accessor for the raw demo OHLCV DataFrame of a symbol (or None)."""
    data = _load_demo_data()
    return data.get(symbol.upper().strip())


def get_provider_status():
    return {
        "provider": config.STOCK_API_PROVIDER or "none (demo mode)",
        "configured": is_provider_configured(),
        "mode": "LIVE" if is_provider_configured() else "DEMO",
        "cachedQuotes": len([k for k in _cache if k.startswith("quote:")]),
    }
