"""
Loads the trained model and produces a predicted price for a symbol given
its recent historical OHLCV data.
"""
import os
import joblib
import pandas as pd

from ml.feature_engineering import build_feature_row

MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.pkl")

_model_bundle = None


def _load_model():
    global _model_bundle
    if _model_bundle is None:
        if not os.path.exists(MODEL_PATH):
            return None
        _model_bundle = joblib.load(MODEL_PATH)
    return _model_bundle


def is_model_available():
    return os.path.exists(MODEL_PATH)


def predict_price(history_df):
    """
    history_df: DataFrame with columns open, high, low, close, volume sorted ascending by date.
    Returns (predicted_price, horizon_days, model_confidence) or (None, None, None) if unavailable.
    """
    bundle = _load_model()
    if bundle is None or len(history_df) < 30:
        return None, None, None

    model = bundle["model"]
    feature_row, engineered = build_feature_row(history_df)
    current_price = float(history_df.iloc[-1]["close"])

    predicted_return = float(model.predict(feature_row)[0])
    predicted_price = current_price * (1 + predicted_return)

    # Approximate a confidence score using agreement across the forest's trees.
    tree_predictions = [tree.predict(feature_row)[0] for tree in model.estimators_]
    spread = max(tree_predictions) - min(tree_predictions)
    confidence = max(30, min(95, round(100 - (spread * 100 * 6))))

    return round(predicted_price, 2), bundle["horizon_days"], int(confidence)
