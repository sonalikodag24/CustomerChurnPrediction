from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "WA_Fn-UseC_-Telco-Customer-Churn.csv"
REPORT_DIR = ROOT / "data" / "reports"


def file_checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    source_bytes = SOURCE.read_bytes()
    df = pd.read_csv(SOURCE)
    total_charges = pd.to_numeric(df["TotalCharges"], errors="coerce")
    allowed_values = {
        "gender": {"Female", "Male"},
        "Partner": {"Yes", "No"},
        "Dependents": {"Yes", "No"},
        "PhoneService": {"Yes", "No"},
        "MultipleLines": {"Yes", "No", "No phone service"},
        "InternetService": {"DSL", "Fiber optic", "No"},
        "OnlineSecurity": {"Yes", "No", "No internet service"},
        "OnlineBackup": {"Yes", "No", "No internet service"},
        "DeviceProtection": {"Yes", "No", "No internet service"},
        "TechSupport": {"Yes", "No", "No internet service"},
        "StreamingTV": {"Yes", "No", "No internet service"},
        "StreamingMovies": {"Yes", "No", "No internet service"},
        "Contract": {"Month-to-month", "One year", "Two year"},
        "PaperlessBilling": {"Yes", "No"},
        "PaymentMethod": {
            "Bank transfer (automatic)", "Credit card (automatic)",
            "Electronic check", "Mailed check",
        },
        "Churn": {"Yes", "No"},
    }
    invalid_values = {
        column: sorted(set(df[column].dropna()) - allowed)
        for column, allowed in allowed_values.items()
    }
    invalid_values["SeniorCitizen"] = sorted(set(df["SeniorCitizen"]) - {0, 1})
    invalid_values["negative_tenure_rows"] = int(df["tenure"].lt(0).sum())
    invalid_values["negative_monthly_charge_rows"] = int(df["MonthlyCharges"].lt(0).sum())
    invalid_values["negative_total_charge_rows"] = int(total_charges.lt(0).sum())

    report = {
        "source": str(SOURCE),
        "encoding": "ASCII (all source bytes are ASCII)",
        "source_bytes_are_ascii": all(byte < 128 for byte in source_bytes),
        "sha256": file_checksum(SOURCE),
        "shape": {"rows": int(len(df)), "columns": int(len(df.columns))},
        "columns": list(df.columns),
        "dtypes": {column: str(dtype) for column, dtype in df.dtypes.items()},
        "missing_values": df.isna().sum().astype(int).to_dict(),
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_customer_ids": int(df["customerID"].duplicated().sum()),
        "churn_distribution": df["Churn"].value_counts(dropna=False).astype(int).to_dict(),
        "churn_rate_percent": round(float(df["Churn"].eq("Yes").mean() * 100), 2),
        "blank_total_charges": int(df["TotalCharges"].astype(str).str.strip().eq("").sum()),
        "numeric_invalid_total_charges": int(
            pd.to_numeric(df["TotalCharges"], errors="coerce").isna().sum()
        ),
        "numeric_ranges": {
            "tenure": [int(df["tenure"].min()), int(df["tenure"].max())],
            "MonthlyCharges": [
                float(df["MonthlyCharges"].min()),
                float(df["MonthlyCharges"].max()),
            ],
            "TotalCharges": [
                float(total_charges.min()),
                float(total_charges.max()),
            ],
        },
        "invalid_values": invalid_values,
        "categorical_values": {
            column: sorted(df[column].dropna().unique().tolist())
            for column in df.select_dtypes(include=["object"]).columns
            if column not in {"customerID", "Churn", "TotalCharges"}
        },
    }

    (REPORT_DIR / "dataset_inspection.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
