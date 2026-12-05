"""
Orchestrates the full prediction pipeline:

  latest price -> historical data -> feature engineering -> ML model
  -> predicted price -> expected change -> risk score -> loss warning
"""
from ml import predict as ml_predict
from ml.feature_engineering import add_features
from services import stock_service, risk_service


def generate_prediction(symbol, horizon_days, risk_thresholds=None):
    symbol = symbol.upper().strip()

    quote = stock_service.get_quote(symbol)
    if quote["price"] is None:
        return None, "No market data is available for this symbol."

    history_df = stock_service.get_history_dataframe(symbol)
    if history_df is None:
        return None, "No historical data is available for this symbol."
    if len(history_df) < 30:
        return None, "Insufficient historical data for a reliable prediction."

    predicted_price, model_horizon, confidence = ml_predict.predict_price(history_df)
    if predicted_price is None:
        return None, "Prediction model is not trained yet. Ask an administrator to train the model."

    current_price = quote["price"]
    expected_change_percent = round(((predicted_price - current_price) / current_price) * 100, 2)
    direction = "BULLISH" if expected_change_percent > 0 else ("BEARISH" if expected_change_percent < 0 else "NEUTRAL")

    engineered = add_features(history_df)
    latest = engineered.iloc[-1]

    risk = risk_service.calculate_risk(
        expected_change_percent=expected_change_percent,
        volatility=float(latest["volatility"]),
        rsi=float(latest["rsi"]),
        momentum=float(latest["momentum"]),
        thresholds=risk_thresholds,
    )

    result = {
        "symbol": symbol,
        "horizon": horizon_days or model_horizon,
        "current_price": current_price,
        "predicted_price": predicted_price,
        "expected_change_percent": expected_change_percent,
        "direction": direction,
        "model_confidence": confidence,
        "risk_score": risk["risk_score"],
        "risk_level": risk["risk_level"],
        "potential_loss_percent": risk["potential_loss_percent"],
        "warning": risk["warning"],
        "warning_message": risk["warning_message"],
        "data_source": quote["dataSource"],
        "last_updated": quote["lastUpdated"],
    }
    return result, None
