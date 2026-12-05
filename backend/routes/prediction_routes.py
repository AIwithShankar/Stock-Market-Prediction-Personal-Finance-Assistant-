"""
ML stock prediction routes.
"""
from flask import Blueprint, request, g

from models.prediction_model import new_prediction_doc, serialize_prediction
from services import prediction_service, risk_service
from utils.auth import token_required
from utils.database import get_db
from utils.responses import success_response, error_response
from utils.validators import require_fields

prediction_bp = Blueprint("prediction", __name__, url_prefix="/api/predictions")


@prediction_bp.route("", methods=["POST"])
@token_required
def create_prediction():
    payload = request.get_json(silent=True) or {}
    missing = require_fields(payload, ["symbol"])
    if missing:
        return error_response(f"Missing required fields: {', '.join(missing)}", 422)

    db = get_db()
    settings = db.system_settings.find_one({}) or {}
    if settings.get("predictionEnabled") is False:
        return error_response("Predictions are currently disabled by the administrator.", 403)

    horizon = int(payload.get("horizon", 7))
    thresholds = risk_service.get_risk_thresholds(settings)

    result, error = prediction_service.generate_prediction(payload["symbol"], horizon, thresholds)
    if error:
        return error_response(error, 422)

    doc = new_prediction_doc(g.current_user["_id"], result)
    db.predictions.insert_one(doc)

    return success_response(result, "Prediction generated successfully")


@prediction_bp.route("/history", methods=["GET"])
@token_required
def prediction_history():
    db = get_db()
    user_id = str(g.current_user["_id"])
    items = list(db.predictions.find({"userId": user_id}).sort("createdAt", -1).limit(50))
    return success_response({"predictions": [serialize_prediction(p) for p in items]})
