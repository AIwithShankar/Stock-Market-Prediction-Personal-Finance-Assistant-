"""
Admin panel routes. Every endpoint requires an active admin JWT
(enforced independently via @admin_required, never trusting the frontend).
"""
from datetime import datetime, timezone

from flask import Blueprint, request, g, Response

from ml import train_model as ml_train
from models.audit_model import serialize_audit_log
from models.budget_model import serialize_budget
from models.expense_model import serialize_expense
from models.portfolio_model import serialize_holding
from models.prediction_model import serialize_prediction
from models.settings_model import DEFAULT_SETTINGS, serialize_settings
from models.stock_model import new_stock_doc, serialize_stock, DEFAULT_STOCKS
from models.user_model import serialize_user
from models.watchlist_model import serialize_watchlist_item
from services import stock_service, report_service
from utils.admin_auth import log_action, count_active_admins
from utils.auth import admin_required
from utils.database import get_db
from utils.responses import success_response, error_response
from utils.validators import require_fields, to_object_id, is_valid_object_id

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


# ---------------------------------------------------------------- dashboard
@admin_bp.route("/dashboard", methods=["GET"])
@admin_required
def admin_dashboard():
    db = get_db()

    total_users = db.users.count_documents({})
    active_users = db.users.count_documents({"status": "active"})
    total_expenses = db.expenses.count_documents({})
    total_predictions = db.predictions.count_documents({})
    high_risk_predictions = db.predictions.count_documents({"riskLevel": {"$in": ["HIGH", "VERY HIGH"]}})

    investment_value = 0.0
    for holding in db.portfolios.find():
        quote = stock_service.get_quote(holding["symbol"])
        if quote["price"] is not None:
            investment_value += quote["price"] * holding["quantity"]

    user_growth = report_service.user_growth_report(db)
    risk_distribution = report_service.risk_analysis_report(db)
    prediction_distribution = report_service.prediction_analysis_report(db)
    expense_breakdown = report_service.expense_analysis_report(db)
    most_searched = report_service.market_usage_report(db)

    provider_status = stock_service.get_provider_status()

    return success_response({
        "totals": {
            "totalUsers": total_users,
            "activeUsers": active_users,
            "totalExpenses": total_expenses,
            "investmentValue": round(investment_value, 2),
            "totalPredictions": total_predictions,
            "highRiskPredictions": high_risk_predictions,
        },
        "charts": {
            "userGrowth": user_growth,
            "riskDistribution": risk_distribution,
            "predictionDistribution": prediction_distribution,
            "expenseBreakdown": expense_breakdown,
            "mostSearchedStocks": most_searched,
        },
        "marketDataStatus": provider_status,
    })


@admin_bp.route("/market/test-connection", methods=["POST"])
@admin_required
def test_market_connection():
    status = stock_service.get_provider_status()
    quote = stock_service.get_quote("RELIANCE")
    ok = quote["price"] is not None
    return success_response({"providerStatus": status, "sampleQuote": quote, "ok": ok})


# ---------------------------------------------------------------- users
@admin_bp.route("/users", methods=["GET"])
@admin_required
def list_users():
    db = get_db()
    query = {}
    search = request.args.get("search")
    role = request.args.get("role")
    status = request.args.get("status")
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}},
        ]
    if role:
        query["role"] = role
    if status:
        query["status"] = status

    users = list(db.users.find(query).sort("createdAt", -1))
    return success_response({"users": [serialize_user(u) for u in users]})


@admin_bp.route("/users/<user_id>", methods=["GET"])
@admin_required
def get_user(user_id):
    obj_id = to_object_id(user_id)
    if not obj_id:
        return error_response("Invalid user id.", 422)
    db = get_db()
    user = db.users.find_one({"_id": obj_id})
    if not user:
        return error_response("User not found.", 404)
    return success_response({"user": serialize_user(user)})


@admin_bp.route("/users/<user_id>", methods=["PUT"])
@admin_required
def update_user(user_id):
    obj_id = to_object_id(user_id)
    if not obj_id:
        return error_response("Invalid user id.", 422)

    db = get_db()
    user = db.users.find_one({"_id": obj_id})
    if not user:
        return error_response("User not found.", 404)

    payload = request.get_json(silent=True) or {}
    updates = {}
    if "name" in payload:
        updates["name"] = payload["name"]
    if "email" in payload:
        updates["email"] = payload["email"].lower().strip()

    if updates:
        db.users.update_one({"_id": obj_id}, {"$set": updates})
        log_action(g.current_user["_id"], "UPDATE_USER", "USER", obj_id, f"Updated fields: {list(updates.keys())}")

    updated = db.users.find_one({"_id": obj_id})
    return success_response({"user": serialize_user(updated)}, "User updated successfully")


@admin_bp.route("/users/<user_id>", methods=["DELETE"])
@admin_required
def delete_user(user_id):
    obj_id = to_object_id(user_id)
    if not obj_id:
        return error_response("Invalid user id.", 422)

    db = get_db()
    user = db.users.find_one({"_id": obj_id})
    if not user:
        return error_response("User not found.", 404)

    if user["role"] == "admin" and user["status"] == "active" and count_active_admins(db, exclude_id=obj_id) == 0:
        return error_response("Cannot delete the last active admin.", 403)

    db.users.delete_one({"_id": obj_id})
    log_action(g.current_user["_id"], "DELETE_USER", "USER", obj_id, f"Deleted user {user.get('email')}")
    return success_response(None, "User deleted successfully")


@admin_bp.route("/users/<user_id>/status", methods=["PATCH"])
@admin_required
def update_user_status(user_id):
    obj_id = to_object_id(user_id)
    if not obj_id:
        return error_response("Invalid user id.", 422)

    payload = request.get_json(silent=True) or {}
    new_status = payload.get("status")
    if new_status not in ("active", "inactive"):
        return error_response("Status must be 'active' or 'inactive'.", 422)

    db = get_db()
    user = db.users.find_one({"_id": obj_id})
    if not user:
        return error_response("User not found.", 404)

    if user["role"] == "admin" and new_status == "inactive" and count_active_admins(db, exclude_id=obj_id) == 0:
        return error_response("Cannot deactivate the last active admin.", 403)

    db.users.update_one({"_id": obj_id}, {"$set": {"status": new_status}})
    action = "ACTIVATE_USER" if new_status == "active" else "DEACTIVATE_USER"
    log_action(g.current_user["_id"], action, "USER", obj_id, f"Status set to {new_status}")

    updated = db.users.find_one({"_id": obj_id})
    return success_response({"user": serialize_user(updated)}, "User status updated")


@admin_bp.route("/users/<user_id>/role", methods=["PATCH"])
@admin_required
def update_user_role(user_id):
    obj_id = to_object_id(user_id)
    if not obj_id:
        return error_response("Invalid user id.", 422)

    payload = request.get_json(silent=True) or {}
    new_role = payload.get("role")
    if new_role not in ("student", "admin"):
        return error_response("Role must be 'student' or 'admin'.", 422)

    db = get_db()
    user = db.users.find_one({"_id": obj_id})
    if not user:
        return error_response("User not found.", 404)

    if user["role"] == "admin" and new_role == "student" and count_active_admins(db, exclude_id=obj_id) == 0:
        return error_response("Cannot demote the last active admin.", 403)

    db.users.update_one({"_id": obj_id}, {"$set": {"role": new_role}})
    log_action(g.current_user["_id"], "CHANGE_ROLE", "USER", obj_id, f"Role set to {new_role}")

    updated = db.users.find_one({"_id": obj_id})
    return success_response({"user": serialize_user(updated)}, "User role updated")


# ---------------------------------------------------------------- budgets
@admin_bp.route("/budgets", methods=["GET"])
@admin_required
def list_budgets():
    db = get_db()
    budgets = list(db.budgets.find())
    result = []
    for b in budgets:
        user = db.users.find_one({"_id": to_object_id(b["userId"])})
        expenses_total = sum(e["amount"] for e in db.expenses.find({"userId": b["userId"]}))
        utilization = round((expenses_total / b["monthlyBudget"]) * 100, 2) if b.get("monthlyBudget") else 0
        item = serialize_budget(b)
        item["studentName"] = user.get("name") if user else "Unknown"
        item["studentEmail"] = user.get("email") if user else "Unknown"
        item["totalExpenses"] = round(expenses_total, 2)
        item["remaining"] = round(b.get("monthlyBudget", 0) - expenses_total, 2)
        item["utilization"] = utilization
        result.append(item)
    return success_response({"budgets": result})


@admin_bp.route("/budgets/<budget_id>", methods=["PUT"])
@admin_required
def update_budget(budget_id):
    obj_id = to_object_id(budget_id)
    if not obj_id:
        return error_response("Invalid budget id.", 422)

    db = get_db()
    budget = db.budgets.find_one({"_id": obj_id})
    if not budget:
        return error_response("Budget not found.", 404)

    payload = request.get_json(silent=True) or {}
    updates = {}
    if "monthlyIncome" in payload:
        updates["monthlyIncome"] = float(payload["monthlyIncome"])
    if "monthlyBudget" in payload:
        updates["monthlyBudget"] = float(payload["monthlyBudget"])
    updates["updatedAt"] = datetime.now(timezone.utc)

    db.budgets.update_one({"_id": obj_id}, {"$set": updates})
    log_action(g.current_user["_id"], "UPDATE_BUDGET", "BUDGET", obj_id, str(updates))

    updated = db.budgets.find_one({"_id": obj_id})
    return success_response({"budget": serialize_budget(updated)}, "Budget updated successfully")


@admin_bp.route("/budgets/<budget_id>", methods=["DELETE"])
@admin_required
def delete_budget(budget_id):
    obj_id = to_object_id(budget_id)
    if not obj_id:
        return error_response("Invalid budget id.", 422)
    db = get_db()
    result = db.budgets.delete_one({"_id": obj_id})
    if result.deleted_count == 0:
        return error_response("Budget not found.", 404)
    log_action(g.current_user["_id"], "UPDATE_BUDGET", "BUDGET", obj_id, "Deleted budget")
    return success_response(None, "Budget deleted successfully")


# ---------------------------------------------------------------- expenses
@admin_bp.route("/expenses", methods=["GET"])
@admin_required
def list_all_expenses():
    db = get_db()
    query = {}
    user_id = request.args.get("userId")
    category = request.args.get("category")
    if user_id:
        query["userId"] = user_id
    if category:
        query["category"] = category

    expenses = list(db.expenses.find(query).sort("date", -1).limit(500))
    result = []
    for e in expenses:
        user = db.users.find_one({"_id": to_object_id(e["userId"])})
        item = serialize_expense(e)
        item["studentName"] = user.get("name") if user else "Unknown"
        item["userId"] = e["userId"]
        result.append(item)
    return success_response({"expenses": result})


@admin_bp.route("/expenses/<expense_id>", methods=["PUT"])
@admin_required
def admin_update_expense(expense_id):
    obj_id = to_object_id(expense_id)
    if not obj_id:
        return error_response("Invalid expense id.", 422)
    db = get_db()
    expense = db.expenses.find_one({"_id": obj_id})
    if not expense:
        return error_response("Expense not found.", 404)

    payload = request.get_json(silent=True) or {}
    updates = {k: v for k, v in payload.items() if k in ("amount", "category", "description", "date")}
    if updates:
        db.expenses.update_one({"_id": obj_id}, {"$set": updates})

    updated = db.expenses.find_one({"_id": obj_id})
    return success_response({"expense": serialize_expense(updated)}, "Expense updated successfully")


@admin_bp.route("/expenses/<expense_id>", methods=["DELETE"])
@admin_required
def admin_delete_expense(expense_id):
    obj_id = to_object_id(expense_id)
    if not obj_id:
        return error_response("Invalid expense id.", 422)
    db = get_db()
    result = db.expenses.delete_one({"_id": obj_id})
    if result.deleted_count == 0:
        return error_response("Expense not found.", 404)
    log_action(g.current_user["_id"], "DELETE_EXPENSE", "EXPENSE", obj_id, "Deleted expense")
    return success_response(None, "Expense deleted successfully")


# ---------------------------------------------------------------- stocks catalog
@admin_bp.route("/stocks", methods=["GET"])
@admin_required
def list_admin_stocks():
    db = get_db()
    if db.stocks.count_documents({}) == 0:
        db.stocks.insert_many([new_stock_doc(**s) for s in DEFAULT_STOCKS])
    stocks = list(db.stocks.find().sort("symbol", 1))
    return success_response({"stocks": [serialize_stock(s) for s in stocks]})


@admin_bp.route("/stocks", methods=["POST"])
@admin_required
def create_stock():
    payload = request.get_json(silent=True) or {}
    missing = require_fields(payload, ["symbol", "company", "exchange"])
    if missing:
        return error_response(f"Missing required fields: {', '.join(missing)}", 422)

    db = get_db()
    if db.stocks.find_one({"symbol": payload["symbol"].upper().strip()}):
        return error_response("A stock with this symbol already exists.", 409)

    doc = new_stock_doc(
        payload["symbol"], payload["company"], payload["exchange"],
        payload.get("sector", "N/A"), payload.get("industry", "N/A"),
        payload.get("status", "active"),
    )
    result = db.stocks.insert_one(doc)
    doc["_id"] = result.inserted_id
    log_action(g.current_user["_id"], "CREATE_STOCK", "STOCK", doc["_id"], doc["symbol"])
    return success_response({"stock": serialize_stock(doc)}, "Stock created successfully", 201)


@admin_bp.route("/stocks/<stock_id>", methods=["PUT"])
@admin_required
def update_stock(stock_id):
    obj_id = to_object_id(stock_id)
    if not obj_id:
        return error_response("Invalid stock id.", 422)
    db = get_db()
    stock = db.stocks.find_one({"_id": obj_id})
    if not stock:
        return error_response("Stock not found.", 404)

    payload = request.get_json(silent=True) or {}
    updates = {k: v for k, v in payload.items() if k in ("company", "exchange", "sector", "industry", "status")}
    if "symbol" in payload:
        updates["symbol"] = payload["symbol"].upper().strip()

    if updates:
        db.stocks.update_one({"_id": obj_id}, {"$set": updates})
        log_action(g.current_user["_id"], "UPDATE_STOCK", "STOCK", obj_id, str(updates))

    updated = db.stocks.find_one({"_id": obj_id})
    return success_response({"stock": serialize_stock(updated)}, "Stock updated successfully")


@admin_bp.route("/stocks/<stock_id>", methods=["DELETE"])
@admin_required
def delete_stock(stock_id):
    obj_id = to_object_id(stock_id)
    if not obj_id:
        return error_response("Invalid stock id.", 422)
    db = get_db()
    stock = db.stocks.find_one({"_id": obj_id})
    if not stock:
        return error_response("Stock not found.", 404)
    db.stocks.delete_one({"_id": obj_id})
    log_action(g.current_user["_id"], "DELETE_STOCK", "STOCK", obj_id, stock.get("symbol"))
    return success_response(None, "Stock deleted successfully")


# ---------------------------------------------------------------- predictions
@admin_bp.route("/predictions", methods=["GET"])
@admin_required
def list_all_predictions():
    db = get_db()
    query = {}
    symbol = request.args.get("symbol")
    risk_level = request.args.get("riskLevel")
    if symbol:
        query["symbol"] = symbol.upper()
    if risk_level:
        query["riskLevel"] = risk_level

    preds = list(db.predictions.find(query).sort("createdAt", -1).limit(500))
    result = []
    for p in preds:
        user = db.users.find_one({"_id": to_object_id(p["userId"])})
        item = serialize_prediction(p, include_user=True)
        item["studentName"] = user.get("name") if user else "Unknown"
        result.append(item)
    return success_response({"predictions": result})


@admin_bp.route("/predictions/<prediction_id>", methods=["DELETE"])
@admin_required
def delete_prediction(prediction_id):
    obj_id = to_object_id(prediction_id)
    if not obj_id:
        return error_response("Invalid prediction id.", 422)
    db = get_db()
    result = db.predictions.delete_one({"_id": obj_id})
    if result.deleted_count == 0:
        return error_response("Prediction not found.", 404)
    log_action(g.current_user["_id"], "DELETE_PREDICTION", "PREDICTION", obj_id, "Deleted prediction")
    return success_response(None, "Prediction deleted successfully")


# ---------------------------------------------------------------- portfolios (view only)
@admin_bp.route("/portfolios", methods=["GET"])
@admin_required
def list_all_portfolios():
    db = get_db()
    holdings = list(db.portfolios.find())
    result = []
    for h in holdings:
        user = db.users.find_one({"_id": to_object_id(h["userId"])})
        quote = stock_service.get_quote(h["symbol"])
        investment_value = round(h["quantity"] * h["buyPrice"], 2)
        item = serialize_holding(h, include_user=True)
        item["studentName"] = user.get("name") if user else "Unknown"
        item["investmentValue"] = investment_value
        if quote["price"] is not None:
            current_value = round(h["quantity"] * quote["price"], 2)
            item["currentValue"] = current_value
            item["profitLoss"] = round(current_value - investment_value, 2)
            item["returnPercent"] = round(((current_value - investment_value) / investment_value) * 100, 2) if investment_value else 0
        else:
            item["currentValue"] = None
            item["profitLoss"] = None
            item["returnPercent"] = None
        result.append(item)
    return success_response({"portfolios": result})


# ---------------------------------------------------------------- watchlists
@admin_bp.route("/watchlists", methods=["GET"])
@admin_required
def list_all_watchlists():
    db = get_db()
    items = list(db.watchlists.find())
    result = []
    for w in items:
        user = db.users.find_one({"_id": to_object_id(w["userId"])})
        item = serialize_watchlist_item(w, include_user=True)
        item["studentName"] = user.get("name") if user else "Unknown"
        result.append(item)
    return success_response({"watchlists": result})


@admin_bp.route("/watchlists/<entry_id>", methods=["DELETE"])
@admin_required
def remove_watchlist_entry(entry_id):
    obj_id = to_object_id(entry_id)
    if not obj_id:
        return error_response("Invalid watchlist id.", 422)
    db = get_db()
    result = db.watchlists.delete_one({"_id": obj_id})
    if result.deleted_count == 0:
        return error_response("Watchlist entry not found.", 404)
    return success_response(None, "Watchlist entry removed")


# ---------------------------------------------------------------- ML model
@admin_bp.route("/model", methods=["GET"])
@admin_required
def get_model_info():
    db = get_db()
    metadata = db.model_metadata.find_one({})
    if metadata:
        metadata.pop("_id", None)
    return success_response({"model": metadata})


@admin_bp.route("/model/train", methods=["POST"])
@admin_required
def retrain_model():
    try:
        metadata = ml_train.train()
    except Exception as exc:
        return error_response(f"Model training failed: {exc}", 500)

    log_action(g.current_user["_id"], "RETRAIN_MODEL", "MODEL", None, f"R2={metadata.get('r2')}")
    return success_response({"model": metadata}, "Model retrained successfully")


# ---------------------------------------------------------------- reports
@admin_bp.route("/reports", methods=["GET"])
@admin_required
def get_report():
    db = get_db()
    report_type = request.args.get("type", "user-growth")
    export = request.args.get("export")

    rows = report_service.build_report(db, report_type)
    if rows is None:
        return error_response("Unknown report type.", 422)

    if export == "csv":
        csv_data = report_service.to_csv(rows)
        return Response(
            csv_data, mimetype="text/csv",
            headers={"Content-Disposition": f"attachment;filename={report_type}.csv"},
        )

    return success_response({"reportType": report_type, "rows": rows})


# ---------------------------------------------------------------- audit logs
@admin_bp.route("/audit-logs", methods=["GET"])
@admin_required
def list_audit_logs():
    db = get_db()
    query = {}
    action = request.args.get("action")
    admin_id = request.args.get("adminId")
    if action:
        query["action"] = action
    if admin_id:
        query["adminId"] = admin_id

    logs = list(db.audit_logs.find(query).sort("timestamp", -1).limit(500))
    result = []
    for log in logs:
        item = serialize_audit_log(log)
        admin_user = db.users.find_one({"_id": to_object_id(log["adminId"])}) if is_valid_object_id(log["adminId"]) else None
        item["adminName"] = admin_user.get("name") if admin_user else "Unknown"
        result.append(item)
    return success_response({"auditLogs": result})


# ---------------------------------------------------------------- settings
@admin_bp.route("/settings", methods=["GET"])
@admin_required
def get_settings():
    db = get_db()
    settings = db.system_settings.find_one({})
    return success_response({"settings": serialize_settings(settings)})


@admin_bp.route("/settings", methods=["PUT"])
@admin_required
def update_settings():
    payload = request.get_json(silent=True) or {}
    db = get_db()

    allowed_keys = set(DEFAULT_SETTINGS.keys())
    updates = {k: v for k, v in payload.items() if k in allowed_keys}

    if "riskThresholds" in updates:
        thresholds = updates["riskThresholds"]
        low, moderate, high = thresholds.get("low", 25), thresholds.get("moderate", 50), thresholds.get("high", 75)
        if not (0 <= low < moderate < high <= 100):
            return error_response("Risk thresholds must be increasing and within 0-100.", 422)

    was_maintenance = False
    existing = db.system_settings.find_one({})
    if existing:
        was_maintenance = existing.get("maintenanceMode", False)

    db.system_settings.update_one({}, {"$set": updates}, upsert=True)

    if updates.get("maintenanceMode") and not was_maintenance:
        log_action(g.current_user["_id"], "ENABLE_MAINTENANCE", "SETTINGS", None, "Maintenance mode enabled")
    log_action(g.current_user["_id"], "UPDATE_SETTINGS", "SETTINGS", None, str(updates))

    updated = db.system_settings.find_one({})
    return success_response({"settings": serialize_settings(updated)}, "Settings updated successfully")
