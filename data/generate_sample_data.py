"""
One-off script used to generate data/sample_stock_data.csv.

This produces DEMO / SYNTHETIC daily OHLCV data using a seeded random walk.
It is NOT real market data. It exists purely so the ML model and demo mode
have realistic-looking historical data to work with when a live market data
provider is not configured.

Run with: python data/generate_sample_data.py
"""
import csv
import os
import random
from datetime import datetime, timedelta

random.seed(42)

STOCKS = {
    "RELIANCE": 1250.0,
    "TCS": 3550.0,
    "INFY": 1450.0,
    "HDFCBANK": 1580.0,
    "ICICIBANK": 1050.0,
    "SBIN": 720.0,
}

TRADING_DAYS = 500  # roughly 2 years of trading days


def business_days(end_date, count):
    days = []
    current = end_date
    while len(days) < count:
        if current.weekday() < 5:
            days.append(current)
        current -= timedelta(days=1)
    return list(reversed(days))


def generate_series(start_price, days):
    rows = []
    price = start_price
    for _ in range(days):
        drift = random.gauss(0.0004, 0.014)
        open_price = price
        close_price = max(1.0, open_price * (1 + drift))
        high_price = max(open_price, close_price) * (1 + abs(random.gauss(0, 0.006)))
        low_price = min(open_price, close_price) * (1 - abs(random.gauss(0, 0.006)))
        volume = int(random.uniform(500000, 15000000))
        rows.append((open_price, high_price, low_price, close_price, volume))
        price = close_price
    return rows


def main():
    end_date = datetime(2026, 8, 21)
    dates = business_days(end_date, TRADING_DAYS)

    out_path = os.path.join(os.path.dirname(__file__), "sample_stock_data.csv")
    with open(out_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "symbol", "open", "high", "low", "close", "volume"])
        for symbol, start_price in STOCKS.items():
            series = generate_series(start_price, len(dates))
            for date, (o, h, l, c, v) in zip(dates, series):
                writer.writerow([
                    date.strftime("%Y-%m-%d"), symbol,
                    round(o, 2), round(h, 2), round(l, 2), round(c, 2), v
                ])

    print(f"Wrote {len(dates) * len(STOCKS)} rows to {out_path}")


if __name__ == "__main__":
    main()
