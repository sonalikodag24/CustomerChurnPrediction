import json
from pathlib import Path

import joblib
import pandas as pd


MODEL_PATH = Path(__file__).resolve().parents[3] / "machine_learning" / "models" / "churn_model.joblib"


class ModelLoader:
    def __init__(self) -> None:
        self.bundle = joblib.load(MODEL_PATH)
        self.pipeline = self.bundle["pipeline"]
        self.feature_list = self.bundle["feature_list"]
        self.version = self.bundle["model_version"]

    def predict(
        self, features: dict, risk_thresholds: dict | None = None
    ) -> tuple[float, str]:
        row = {feature: features.get(feature) for feature in self.feature_list}
        probability = float(self.pipeline.predict_proba(pd.DataFrame([row]))[0, 1])
        thresholds = risk_thresholds or {"low": 0.30, "high": 0.60}
        if probability < thresholds["low"]:
            risk = "Low"
        elif probability < thresholds["high"]:
            risk = "Medium"
        else:
            risk = "High"
        return probability, risk


model_loader = ModelLoader()
