"""
Singleton system settings document helpers.
"""

DEFAULT_SETTINGS = {
    "appName": "StudentBudget Investor",
    "registrationEnabled": True,
    "predictionEnabled": True,
    "demoMode": True,
    "maintenanceMode": False,
    "riskThresholds": {
        "low": 25,
        "moderate": 50,
        "high": 75,
    },
    "budgetWarningThreshold": 80,
    "portfolioConcentrationThreshold": 60,
    "affordabilityThreshold": 70,
}


def serialize_settings(settings):
    if not settings:
        return DEFAULT_SETTINGS
    return {
        "appName": settings.get("appName", DEFAULT_SETTINGS["appName"]),
        "registrationEnabled": settings.get("registrationEnabled", True),
        "predictionEnabled": settings.get("predictionEnabled", True),
        "demoMode": settings.get("demoMode", True),
        "maintenanceMode": settings.get("maintenanceMode", False),
        "riskThresholds": settings.get("riskThresholds", DEFAULT_SETTINGS["riskThresholds"]),
        "budgetWarningThreshold": settings.get("budgetWarningThreshold", 80),
        "portfolioConcentrationThreshold": settings.get("portfolioConcentrationThreshold", 60),
        "affordabilityThreshold": settings.get("affordabilityThreshold", 70),
    }
