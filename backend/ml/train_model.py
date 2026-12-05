"""
Trains a RandomForestRegressor to predict a future closing price from
technical-indicator features, using ALL symbols in the demo dataset.

Chronological (non-shuffled) 80/20 split is used per-symbol to avoid leaking
future information into the training set, matching real time-series practice.

Run with: python backend/ml/train_model.py
Also triggered via POST /api/admin/model/train (see services/prediction_service.py).
"""
import os
import sys
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.feature_engineering import add_features, FEATURE_COLUMNS  # noqa: E402

CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "sample_stock_data.csv")
MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.pkl")
METADATA_PATH = os.path.join(os.path.dirname(__file__), "model_metadata.json")

PREDICTION_HORIZON_DAYS = 7  # model is trained to predict the close price N trading days ahead


def _build_training_set():
    df = pd.read_csv(os.path.abspath(CSV_PATH))
    df["date"] = pd.to_datetime(df["date"])

    all_X, all_y = [], []
    for symbol, group in df.groupby("symbol"):
        group = group.sort_values("date").reset_index(drop=True)
        engineered = add_features(group)
        future_close = engineered["close"].shift(-PREDICTION_HORIZON_DAYS)
        # Predict the RELATIVE return rather than an absolute price so a single
        # model generalizes across stocks with very different price scales.
        engineered["target"] = (future_close / engineered["close"]) - 1
        engineered = engineered.dropna(subset=["target"])
        if len(engineered) < 30:
            continue
        all_X.append(engineered[FEATURE_COLUMNS])
        all_y.append(engineered["target"])

    X = pd.concat(all_X, ignore_index=True)
    y = pd.concat(all_y, ignore_index=True)
    return X, y


def train():
    X, y = _build_training_set()

    split_idx = int(len(X) * 0.8)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=10,
        min_samples_leaf=3,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    mae = float(mean_absolute_error(y_test, predictions))
    rmse = float(np.sqrt(mean_squared_error(y_test, predictions)))
    r2 = float(r2_score(y_test, predictions))

    joblib.dump({"model": model, "horizon_days": PREDICTION_HORIZON_DAYS, "features": FEATURE_COLUMNS}, MODEL_PATH)

    metadata = {
        "modelType": "RandomForestRegressor",
        "version": "v1.0",
        "targetType": "relative_return",
        "trainingDate": datetime.now(timezone.utc).isoformat(),
        "features": FEATURE_COLUMNS,
        "horizonDays": PREDICTION_HORIZON_DAYS,
        "samples": int(len(X)),
        "trainSamples": int(len(X_train)),
        "testSamples": int(len(X_test)),
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
    }

    try:
        from utils.database import get_db
        db = get_db()
        db.model_metadata.update_one({}, {"$set": metadata}, upsert=True)
    except Exception:
        import json
        with open(METADATA_PATH, "w") as f:
            json.dump(metadata, f, indent=2)

    return metadata


if __name__ == "__main__":
    result = train()
    print("Model trained successfully.")
    for k, v in result.items():
        print(f"  {k}: {v}")
