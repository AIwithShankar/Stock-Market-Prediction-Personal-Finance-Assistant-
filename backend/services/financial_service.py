"""
Rule-based financial education assistant.

Architecture is provider-independent: `answer()` is the single entry point
used by the route layer. An LLM-backed provider could later be swapped in
here without changing the API contract.
"""
import re


def _format_money(amount):
    return f"₹{amount:,.0f}"


def compute_financial_health(income, expenses, budget, available_balance):
    """Educational 0-100 score. NOT a scientifically validated financial score."""
    if income <= 0:
        return 0, "Insufficient Data", []

    savings = max(0, income - expenses)
    savings_rate = (savings / income) * 100 if income else 0
    utilization = (expenses / budget) * 100 if budget else 100

    savings_score = min(40, savings_rate * 0.4)
    utilization_score = max(0, 30 - max(0, utilization - 60) * 0.5)
    balance_score = min(20, (available_balance / income) * 20) if income else 0
    consistency_score = 10  # placeholder baseline; would use expense variance with more data

    score = int(max(0, min(100, savings_score + utilization_score + balance_score + consistency_score)))

    if score >= 80:
        label = "Excellent"
    elif score >= 60:
        label = "Good"
    elif score >= 40:
        label = "Fair"
    else:
        label = "Needs Attention"

    recommendations = []
    if savings_rate < 15:
        recommendations.append("Try to save at least 15-20% of your income each month.")
    if utilization > 80:
        recommendations.append("Your budget utilization is high. Review discretionary categories like Entertainment and Shopping.")
    if available_balance < income * 0.1:
        recommendations.append("Your available balance is low. Consider building a small emergency buffer.")
    if not recommendations:
        recommendations.append("You're managing your budget well. Keep tracking your expenses regularly.")

    return score, label, recommendations


def compute_dashboard_summary(db, user_id, stock_service_module=None):
    """Aggregates budget, income, expenses, and portfolio data for a student."""
    from datetime import datetime, timezone

    user_id = str(user_id)
    month_prefix = datetime.now(timezone.utc).strftime("%Y-%m")

    budget_doc = db.budgets.find_one({"userId": user_id}) or {}
    monthly_income_baseline = budget_doc.get("monthlyIncome", 0)
    monthly_budget = budget_doc.get("monthlyBudget", 0)

    extra_income = sum(
        i["amount"] for i in db.income.find({"userId": user_id})
        if str(i.get("date", "")).startswith(month_prefix)
    )
    total_income = monthly_income_baseline + extra_income

    total_expenses = sum(
        e["amount"] for e in db.expenses.find({"userId": user_id})
        if str(e.get("date", "")).startswith(month_prefix)
    )

    available_balance = round(total_income - total_expenses, 2)
    savings = round(max(0, available_balance), 2)
    utilization = round((total_expenses / monthly_budget) * 100, 2) if monthly_budget else 0

    investment_value = 0.0
    portfolio_pl = 0.0
    if stock_service_module:
        for holding in db.portfolios.find({"userId": user_id}):
            quote = stock_service_module.get_quote(holding["symbol"])
            if quote["price"] is not None:
                current_value = quote["price"] * holding["quantity"]
                investment_value += current_value
                portfolio_pl += current_value - (holding["buyPrice"] * holding["quantity"])

    score, label, recommendations = compute_financial_health(
        total_income, total_expenses, monthly_budget, available_balance
    )

    return {
        "monthlyIncome": round(total_income, 2),
        "totalExpenses": round(total_expenses, 2),
        "availableBalance": available_balance,
        "savings": savings,
        "monthlyBudget": monthly_budget,
        "budgetUtilization": utilization,
        "investmentValue": round(investment_value, 2),
        "portfolioPL": round(portfolio_pl, 2),
        "financialHealth": {"score": score, "label": label, "recommendations": recommendations},
    }


def answer(message, context):
    """
    context: {
      "available_balance": float, "income": float, "expenses": float,
      "savings": float, "budget_utilization": float
    }
    """
    text = (message or "").lower().strip()
    balance = context.get("available_balance", 0)
    income = context.get("income", 0)
    expenses = context.get("expenses", 0)
    savings = context.get("savings", 0)
    utilization = context.get("budget_utilization", 0)

    if not text:
        return ("Hi! I'm your financial assistant. Ask me about your budget, savings, "
                "or whether a virtual investment might be affordable right now.")

    if re.search(r"\b(afford|invest|buy)\b", text):
        return (
            f"You currently have {_format_money(balance)} available this month. "
            "Before making a virtual investment, review your upcoming expenses and keep an "
            "emergency buffer. Remember: this platform only supports virtual, educational investing."
        )

    if re.search(r"\bsav(e|ings)\b", text):
        return (
            f"You have saved {_format_money(savings)} so far this month "
            f"out of {_format_money(income)} income. Consistently saving 15-20% of your "
            "income is a common educational guideline for students."
        )

    if re.search(r"\bbudget\b", text):
        status = "on track" if utilization < 80 else ("close to your limit" if utilization < 100 else "over your limit")
        return (
            f"You've used {utilization:.0f}% of your monthly budget, which means you're {status}. "
            "Review your expense categories if you'd like to free up more room."
        )

    if re.search(r"\bexpense", text):
        return (
            f"You've spent {_format_money(expenses)} so far this month. "
            "Check the Expenses page to break this down by category."
        )

    if re.search(r"\brisk\b", text):
        return (
            "Every investment, including virtual ones on this platform, carries risk. "
            "Look at the risk score and potential downside shown for each stock before adding it "
            "to your virtual portfolio. This is educational guidance, not personalized financial advice."
        )

    if re.search(r"\b(left|remaining|balance)\b", text):
        return (
            f"You currently have {_format_money(balance)} available. Review upcoming expenses and "
            "maintain an emergency buffer before considering virtual investments."
        )

    return (
        "I can help with questions about your budget, savings, expenses, affordability, and risk. "
        "Try asking, for example, \"How much can I afford to invest?\" or \"How am I doing on my budget?\""
    )
