"""
MongoDB connection helper and index initialization.
"""
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ServerSelectionTimeoutError

from config import config

_client = None
_db = None


def get_client():
    global _client
    if _client is None:
        _client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=5000)
    return _client


def get_db():
    global _db
    if _db is None:
        client = get_client()
        _db = client.get_database()
    return _db


def check_connection():
    try:
        get_client().admin.command("ping")
        return True
    except ServerSelectionTimeoutError:
        return False


def create_indexes():
    """Create MongoDB indexes required by the application."""
    db = get_db()

    db.users.create_index([("email", ASCENDING)], unique=True)

    db.expenses.create_index([("userId", ASCENDING)])
    db.expenses.create_index([("date", DESCENDING)])

    db.budgets.create_index([("userId", ASCENDING)], unique=True)

    db.income.create_index([("userId", ASCENDING)])

    db.portfolios.create_index([("userId", ASCENDING)])

    db.predictions.create_index([("userId", ASCENDING)])
    db.predictions.create_index([("symbol", ASCENDING)])

    db.watchlists.create_index([("userId", ASCENDING)])
    db.watchlists.create_index([("userId", ASCENDING), ("symbol", ASCENDING)], unique=True)

    db.audit_logs.create_index([("adminId", ASCENDING)])
    db.audit_logs.create_index([("timestamp", DESCENDING)])

    db.stocks.create_index([("symbol", ASCENDING)], unique=True)
