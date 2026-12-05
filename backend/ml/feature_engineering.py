"""
Feature engineering shared by training and prediction.

Given a chronologically-sorted OHLCV DataFrame for a single symbol, computes
technical indicators used as model inputs.
"""
import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "open", "high", "low", "close", "volume",
    "daily_return", "sma5", "sma20", "ema12", "ema26",
    "rsi", "volatility", "momentum",
]


def compute_rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50)


def add_features(df):
    """df must have columns: open, high, low, close, volume, sorted by date ascending."""
    df = df.copy().reset_index(drop=True)

    df["daily_return"] = df["close"].pct_change()
    df["sma5"] = df["close"].rolling(window=5, min_periods=1).mean()
    df["sma20"] = df["close"].rolling(window=20, min_periods=1).mean()
    df["ema12"] = df["close"].ewm(span=12, adjust=False).mean()
    df["ema26"] = df["close"].ewm(span=26, adjust=False).mean()
    df["rsi"] = compute_rsi(df["close"])
    df["volatility"] = df["daily_return"].rolling(window=10, min_periods=1).std()
    df["momentum"] = df["close"] - df["close"].shift(10)

    df["daily_return"] = df["daily_return"].fillna(0)
    df["volatility"] = df["volatility"].fillna(0)
    df["momentum"] = df["momentum"].fillna(0)

    df = df.bfill().fillna(0)
    return df


def build_feature_row(df):
    """Return the most recent feature row (as a DataFrame with one row) for prediction."""
    engineered = add_features(df)
    latest = engineered.iloc[[-1]][FEATURE_COLUMNS]
    return latest, engineered
