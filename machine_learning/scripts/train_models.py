from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_score,
    train_test_split,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed" / "telco_customer_churn_cleaned.csv"
SOURCE = ROOT / "WA_Fn-UseC_-Telco-Customer-Churn.csv"
MODEL_DIR = ROOT / "machine_learning" / "models"
REPORT_DIR = ROOT / "machine_learning" / "reports"


def checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def evaluate(model: Pipeline, X_test: pd.DataFrame, y_test: pd.Series) -> dict:
    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)
    return {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(precision_score(y_test, predictions, zero_division=0)),
        "recall": float(recall_score(y_test, predictions, zero_division=0)),
        "f1_score": float(f1_score(y_test, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
        "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
        "classification_report": classification_report(
            y_test, predictions, output_dict=True, zero_division=0
        ),
    }


def main() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(DATA)
    y = df["Churn"].map({"No": 0, "Yes": 1})
    excluded = {"customerID", "Churn", "gender", "SeniorCitizen"}
    features = [column for column in df.columns if column not in excluded]
    X = df[features]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=42
    )

    categorical = X.select_dtypes(include=["object", "category"]).columns.tolist()
    numerical = X.select_dtypes(include=["number"]).columns.tolist()

    preprocessing = ColumnTransformer(
        transformers=[
            (
                "categorical",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        (
                            "encoder",
                            OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                        ),
                    ]
                ),
                categorical,
            ),
            (
                "numerical",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                numerical,
            ),
        ]
    )

    candidates = {
        "logistic_regression": LogisticRegression(
            class_weight="balanced", max_iter=2000, random_state=42
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=300,
            max_depth=12,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            random_state=42,
            n_jobs=-1,
        ),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    results = {}
    fitted = {}
    for name, estimator in candidates.items():
        pipeline = Pipeline(
            steps=[("preprocessing", preprocessing), ("classifier", estimator)]
        )
        cv_auc = cross_val_score(
            pipeline, X_train, y_train, cv=cv, scoring="roc_auc", n_jobs=-1
        )
        pipeline.fit(X_train, y_train)
        metrics = evaluate(pipeline, X_test, y_test)
        metrics["cv_roc_auc_mean"] = float(cv_auc.mean())
        metrics["cv_roc_auc_std"] = float(cv_auc.std())
        results[name] = metrics
        fitted[name] = pipeline

    selected_name = max(
        results, key=lambda name: results[name]["cv_roc_auc_mean"]
    )
    selected = fitted[selected_name]
    timestamp = datetime.now(timezone.utc).isoformat()
    version = f"churnshield-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    model_path = MODEL_DIR / "churn_model.joblib"
    joblib.dump(
        {
            "pipeline": selected,
            "model_name": selected_name,
            "model_version": version,
            "training_timestamp": timestamp,
            "dataset_checksum": checksum(SOURCE),
            "training_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "feature_list": features,
            "excluded_features": sorted(excluded),
            "target_definition": {"column": "Churn", "No": 0, "Yes": 1},
            "decision_threshold": 0.5,
            "selection_criterion": "Highest mean stratified 5-fold ROC-AUC on training data; holdout test metrics were not used for model selection.",
            "risk_thresholds": {
                "low_below": 0.30,
                "medium_below": 0.60,
                "high_at_or_above": 0.60,
            },
            "metrics": results[selected_name],
            "model_comparison": results,
        },
        model_path,
    )

    report = {
        "selected_model": selected_name,
        "model_version": version,
        "training_timestamp": timestamp,
        "dataset_checksum": checksum(SOURCE),
        "cleaned_dataset_rows": int(len(df)),
        "training_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "feature_list": features,
        "excluded_features": ["Churn", "SeniorCitizen", "customerID", "gender"],
        "fairness_note": "gender and SeniorCitizen were excluded from the operational model to reduce protected-attribute influence.",
        "target_definition": "Churn=Yes means historical churn.",
        "model_comparison": results,
        "decision_threshold": 0.5,
        "selection_criterion": "Highest mean stratified 5-fold ROC-AUC on training data; holdout test metrics were not used for model selection.",
        "risk_thresholds": {"low": "<0.30", "medium": "0.30-<0.60", "high": ">=0.60"},
        "model_artifact": str(model_path),
    }
    report_path = REPORT_DIR / "model_evaluation.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
