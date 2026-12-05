"""
Risk engine: converts model output + technical indicators into an
educational risk score (0-100), risk level, and warning message.

This score is a heuristic, educational indicator only. It does NOT
guarantee future outcomes.
"""


def get_risk_thresholds(settings=None):
    if settings and settings.get("riskThresholds"):
        return settings["riskThresholds"]
    return {"low": 25, "moderate": 50, "high": 75}


def _risk_level(score, thresholds):
    if score <= thresholds.get("low", 25):
        return "LOW"
    if score <= thresholds.get("moderate", 50):
        return "MODERATE"
    if score <= thresholds.get("high", 75):
        return "HIGH"
    return "VERY HIGH"


def calculate_risk(expected_change_percent, volatility, rsi, momentum, thresholds=None):
    """
    Combines several signals into a single 0-100 risk score:
      - Larger magnitude expected moves increase risk (uncertainty cuts both ways).
      - Higher historical volatility increases risk.
      - RSI far from 50 (overbought/oversold) increases risk.
      - Strong momentum (either direction) increases risk slightly.
    """
    thresholds = thresholds or {"low": 25, "moderate": 50, "high": 75}

    magnitude_score = min(40, abs(expected_change_percent) * 4)
    volatility_score = min(30, (volatility or 0) * 100 * 6)
    rsi_distance = abs((rsi or 50) - 50)
    rsi_score = min(20, rsi_distance * 0.5)
    momentum_score = min(10, abs(momentum or 0) * 0.02)

    raw_score = magnitude_score + volatility_score + rsi_score + momentum_score
    risk_score = int(max(0, min(100, round(raw_score))))
    risk_level = _risk_level(risk_score, thresholds)

    potential_loss_percent = round(expected_change_percent, 2) if expected_change_percent < 0 else 0.0

    warning = potential_loss_percent < 0
    if warning:
        warning_message = (
            f"The model predicts a possible decline of approximately "
            f"{abs(potential_loss_percent):.2f}%. Predictions may be inaccurate. "
            f"Review the risk before adding this stock to your virtual portfolio."
        )
    else:
        warning_message = (
            "The model predicts a possible upside, but predictions may be inaccurate. "
            "Review the risk level before making virtual investment decisions."
        )

    return {
        "risk_score": risk_score,
        "risk_level": risk_level,
        "potential_loss_percent": potential_loss_percent,
        "warning": warning,
        "warning_message": warning_message,
    }


def affordability_check(investment_amount, available_balance, threshold_percent=70):
    if available_balance is None or available_balance <= 0:
        usage_percent = 100.0
    else:
        usage_percent = round((investment_amount / available_balance) * 100, 2)

    triggered = usage_percent >= threshold_percent
    message = None
    if triggered:
        message = (
            f"This virtual investment would use approximately {usage_percent:.0f}% of your "
            f"available balance. Review upcoming expenses and maintain an emergency buffer."
        )
    return {"usage_percent": usage_percent, "warning": triggered, "warning_message": message}


def concentration_check(stock_value, total_portfolio_value, threshold_percent=60):
    if total_portfolio_value is None or total_portfolio_value <= 0:
        return {"concentration_percent": 0.0, "warning": False, "warning_message": None}

    concentration = round((stock_value / total_portfolio_value) * 100, 2)
    triggered = concentration >= threshold_percent
    message = None
    if triggered:
        message = "Most of your virtual portfolio is concentrated in one stock."
    return {"concentration_percent": concentration, "warning": triggered, "warning_message": message}


def budget_warning(utilization_percent, warning_threshold=80):
    if utilization_percent >= 100:
        return {"level": "exceeded", "message": "🔴 You have exceeded your monthly budget."}
    if utilization_percent >= warning_threshold:
        return {"level": "warning", "message": f"⚠️ You have used {utilization_percent:.0f}% of your monthly budget."}
    return {"level": "normal", "message": None}
