"""
Audit log document helpers.
"""

VALID_ACTIONS = (
    "LOGIN", "LOGOUT", "CREATE_USER", "UPDATE_USER", "DELETE_USER",
    "CHANGE_ROLE", "ACTIVATE_USER", "DEACTIVATE_USER", "UPDATE_BUDGET",
    "DELETE_EXPENSE", "CREATE_STOCK", "UPDATE_STOCK", "DELETE_STOCK",
    "DELETE_PREDICTION", "UPDATE_SETTINGS", "RETRAIN_MODEL",
    "ENABLE_MAINTENANCE",
)


def serialize_audit_log(log):
    if not log:
        return None
    return {
        "id": str(log["_id"]),
        "adminId": log.get("adminId"),
        "action": log.get("action"),
        "targetType": log.get("targetType"),
        "targetId": log.get("targetId"),
        "details": log.get("details", ""),
        "timestamp": log.get("timestamp").isoformat() if log.get("timestamp") else None,
    }
