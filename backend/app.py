"""
StudentBudget Investor - Flask application entry point.

Serves the REST API under /api/* and the static frontend at /.
"""
import os
import traceback

from flask import Flask, g, jsonify, request, send_from_directory
from flask_cors import CORS

from config import config
from utils.auth import decode_token
from utils.database import check_connection, create_indexes, get_db
from utils.responses import error_response, success_response

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")

# Endpoints reachable even while maintenance mode is enabled.
MAINTENANCE_EXEMPT_PREFIXES = ("/api/admin", "/api/auth", "/api/health")


def create_app():
    app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
    CORS(app)

    from routes.auth_routes import auth_bp
    from routes.dashboard_routes import dashboard_bp
    from routes.budget_routes import budget_bp
    from routes.expense_routes import expense_bp
    from routes.income_routes import income_bp
    from routes.stock_routes import stock_bp
    from routes.prediction_routes import prediction_bp
    from routes.portfolio_routes import portfolio_bp
    from routes.watchlist_routes import watchlist_bp
    from routes.admin_routes import admin_bp
    from routes.assistant_routes import assistant_bp

    for bp in (auth_bp, dashboard_bp, budget_bp, expense_bp, income_bp,
               stock_bp, prediction_bp, portfolio_bp, watchlist_bp, admin_bp, assistant_bp):
        app.register_blueprint(bp)

    @app.before_request
    def enforce_maintenance_mode():
        path = request.path
        if not path.startswith("/api/"):
            return None
        if any(path.startswith(p) for p in MAINTENANCE_EXEMPT_PREFIXES):
            return None

        try:
            db = get_db()
            settings = db.system_settings.find_one({})
        except Exception:
            return None

        if not settings or not settings.get("maintenanceMode"):
            return None

        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            payload = decode_token(auth_header.split(" ", 1)[1].strip())
            if payload and payload.get("role") == "admin":
                return None

        return error_response(
            "StudentBudget Investor is currently undergoing maintenance.", 503
        )

    @app.route("/api/health", methods=["GET"])
    def health():
        db_connected = check_connection()
        return success_response({
            "status": "ok",
            "database": "connected" if db_connected else "disconnected",
        }) if db_connected else (
            jsonify({"status": "degraded", "database": "disconnected"}), 503
        )

    @app.errorhandler(404)
    def not_found(_e):
        if request.path.startswith("/api/"):
            return error_response("Endpoint not found.", 404)
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.errorhandler(500)
    def internal_error(e):
        if config.DEBUG:
            traceback.print_exc()
        return error_response("An internal server error occurred.", 500)

    @app.errorhandler(Exception)
    def handle_exception(e):
        from werkzeug.exceptions import HTTPException
        if isinstance(e, HTTPException):
            return error_response(e.description or e.name, e.code)
        if config.DEBUG:
            traceback.print_exc()
        return error_response(f"Unexpected error: {e}" if config.DEBUG else "An internal server error occurred.", 500)

    # ---- Frontend static serving ----
    @app.route("/")
    def serve_index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.route("/<path:filename>")
    def serve_static(filename):
        full_path = os.path.join(FRONTEND_DIR, filename)
        if os.path.isfile(full_path):
            return send_from_directory(FRONTEND_DIR, filename)
        return send_from_directory(FRONTEND_DIR, "index.html")

    with app.app_context():
        try:
            create_indexes()
        except Exception as exc:
            print(f"[startup] Warning: could not create indexes: {exc}")

    return app


app = create_app()

if __name__ == "__main__":
    print(f"StudentBudget Investor starting on http://localhost:{config.PORT}")
    print(f"Demo market data mode: {'DISABLED (live provider configured)' if config.HAS_STOCK_PROVIDER else 'ENABLED'}")
    app.run(host="0.0.0.0", port=config.PORT, debug=config.DEBUG)
