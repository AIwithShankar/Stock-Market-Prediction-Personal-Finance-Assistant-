"""
Prediction document helpers.
"""
from datetime import datetime, timezone


def new_prediction_doc(user_id, result):
    return {
        "userId": str(user_id),
        "symbol": result["symbol"],
        "horizon": result["horizon"],
        "currentPrice": result["current_price"],
        "predictedPrice": result["predicted_price"],
        "expectedChangePercent": result["expected_change_percent"],
        "direction": result["direction"],
        "modelConfidence": result["model_confidence"],
        "riskScore": result["risk_score"],
        "riskLevel": result["risk_level"],
        "potentialLossPercent": result["potential_loss_percent"],
        "dataSource": result.get("data_source", "UNKNOWN"),
        "createdAt": datetime.now(timezone.utc),
    }


def serialize_prediction(pred, include_user=False):
    if not pred:
        return None
    data = {
        "id": str(pred["_id"]),
        "symbol": pred.get("symbol"),
        "horizon": pred.get("horizon"),
        "currentPrice": pred.get("currentPrice"),
        "predictedPrice": pred.get("predictedPrice"),
        "expectedChangePercent": pred.get("expectedChangePercent"),
        "direction": pred.get("direction"),
        "modelConfidence": pred.get("modelConfidence"),
        "riskScore": pred.get("riskScore"),
        "riskLevel": pred.get("riskLevel"),
        "potentialLossPercent": pred.get("potentialLossPercent"),
        "dataSource": pred.get("dataSource"),
        "createdAt": pred.get("createdAt").isoformat() if pred.get("createdAt") else None,
    }
    if include_user:
        data["userId"] = pred.get("userId")
    return data
