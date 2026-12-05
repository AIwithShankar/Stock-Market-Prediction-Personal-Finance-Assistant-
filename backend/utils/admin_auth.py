"""
Audit logging helper used by admin routes.
Every sensitive admin action should be recorded via log_action().
"""
from datetime import datetime, timezone

from utils.database import get_db


def log_action(admin_id, action, target_type=None, target_id=None, details=""):
    db = get_db()
    db.audit_logs.insert_one({
        "adminId": str(admin_id),
        "action": action,
        "targetType": target_type,
        "targetId": str(target_id) if target_id is not None else None,
        "details": details,
        "timestamp": datetime.now(timezone.utc),
    })


def count_active_admins(db, exclude_id=None):
    query = {"role": "admin", "status": "active"}
    if exclude_id is not None:
        query["_id"] = {"$ne": exclude_id}
    return db.users.count_documents(query)
