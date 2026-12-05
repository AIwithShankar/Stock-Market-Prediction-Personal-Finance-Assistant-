"""
Admin reporting: aggregates platform data into report rows and CSV export.
"""
import csv
import io
from datetime import datetime, timezone


def user_growth_report(db):
    pipeline = [
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$createdAt"}},
            "count": {"$sum": 1},
        }},
        {"$sort": {"_id": 1}},
    ]
    return list(db.users.aggregate(pipeline))


def expense_analysis_report(db):
    pipeline = [
        {"$group": {"_id": "$category", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}},
        {"$sort": {"total": -1}},
    ]
    return list(db.expenses.aggregate(pipeline))


def budget_utilization_report(db):
    budgets = list(db.budgets.find())
    result = []
    for b in budgets:
        total_expenses = sum(
            e["amount"] for e in db.expenses.find({"userId": b["userId"]})
        )
        utilization = (total_expenses / b["monthlyBudget"] * 100) if b.get("monthlyBudget") else 0
        result.append({
            "userId": b["userId"],
            "monthlyBudget": b.get("monthlyBudget", 0),
            "totalExpenses": total_expenses,
            "utilizationPercent": round(utilization, 2),
        })
    return result


def investment_analysis_report(db):
    pipeline = [
        {"$group": {
            "_id": "$symbol",
            "totalQuantity": {"$sum": "$quantity"},
            "holdings": {"$sum": 1},
        }},
        {"$sort": {"holdings": -1}},
    ]
    return list(db.portfolios.aggregate(pipeline))


def prediction_analysis_report(db):
    pipeline = [
        {"$group": {
            "_id": "$symbol",
            "count": {"$sum": 1},
            "avgExpectedChange": {"$avg": "$expectedChangePercent"},
        }},
        {"$sort": {"count": -1}},
    ]
    return list(db.predictions.aggregate(pipeline))


def risk_analysis_report(db):
    pipeline = [
        {"$group": {"_id": "$riskLevel", "count": {"$sum": 1}}},
    ]
    return list(db.predictions.aggregate(pipeline))


def market_usage_report(db):
    pipeline = [
        {"$group": {"_id": "$symbol", "watchers": {"$sum": 1}}},
        {"$sort": {"watchers": -1}},
    ]
    return list(db.watchlists.aggregate(pipeline))


REPORT_BUILDERS = {
    "user-growth": user_growth_report,
    "expense-analysis": expense_analysis_report,
    "budget-utilization": budget_utilization_report,
    "investment-analysis": investment_analysis_report,
    "prediction-analysis": prediction_analysis_report,
    "risk-analysis": risk_analysis_report,
    "market-usage": market_usage_report,
}


def build_report(db, report_type):
    builder = REPORT_BUILDERS.get(report_type)
    if not builder:
        return None
    rows = builder(db)
    normalized = []
    for row in rows:
        row = dict(row)
        if "_id" in row:
            row["label"] = row.pop("_id")
        normalized.append(row)
    return normalized


def to_csv(rows):
    output = io.StringIO()
    if not rows:
        output.write("no_data\n")
        return output.getvalue()

    fieldnames = sorted({key for row in rows for key in row.keys()})
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return output.getvalue()
