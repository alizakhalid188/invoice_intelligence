import joblib

from pathlib import Path
from functools import lru_cache

from app.ml.features import (
    FEATURES,
    NEW_VENDOR_THRESHOLD_DAYS,
    RAPID_INVOICING_BASELINE,
    UNUSUAL_AMOUNT_BASELINE,
    engineer_record,
)


MODEL_DIR = (
    Path(__file__).resolve().parents[1]
    / "ml"
    / "saved_models"
)

MODEL_FILES = {
    "logistic_regression": "logistic_regression.joblib",
    "naive_bayes": "naive_bayes.joblib",
}


@lru_cache(maxsize=2)
def load_model(model_name: str):
    model_path = MODEL_DIR / model_name

    if not model_path.exists():
        raise FileNotFoundError(
            f"Model not found: {model_path}. "
            "Train it with: python -m app.scripts.train_model"
        )

    saved_model = joblib.load(model_path)

    # Fall back to the canonical list for models saved before metadata.
    return saved_model["pipeline"], saved_model.get("features", FEATURES)


def predict_invoice_risk(
    invoice_data: dict,
    model_choice: str = "logistic_regression",
):
    if model_choice not in MODEL_FILES:
        raise ValueError("Invalid model selection.")

    model, features = load_model(MODEL_FILES[model_choice])

    # Rebuild the engineered features exactly as training did.
    prepared = engineer_record(invoice_data)

    # Prepare input in the exact training feature order.
    input_data = [[float(prepared[feature]) for feature in features]]

    prediction = int(model.predict(input_data)[0])

    probability = float(model.predict_proba(input_data)[0][1])

    risk_percentage = round(probability * 100, 2)

    if risk_percentage < 30:
        risk_level = "Low"
    elif risk_percentage < 60:
        risk_level = "Medium"
    else:
        risk_level = "High"

    # Explain the relevant risk indicators.
    indicators = []

    if prepared["vendor_age_days"] < NEW_VENDOR_THRESHOLD_DAYS:
        indicators.append("New vendor")

    if prepared["amount_deviation_ratio"] > UNUSUAL_AMOUNT_BASELINE:
        indicators.append("Unusual invoice amount")

    if prepared["invoices_last_30_days"] > RAPID_INVOICING_BASELINE:
        indicators.append("High recent invoice frequency")

    if int(prepared["is_weekend"]) == 1:
        indicators.append("Invoice issued on weekend")

    return {
        "prediction": (
            "Suspicious" if prediction == 1 else "Normal"
        ),
        "risk_probability": risk_percentage,
        "risk_level": risk_level,
        "risk_indicators": indicators,
        "model_used": model_choice,
    }
