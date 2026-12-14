from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "WA_Fn-UseC_-Telco-Customer-Churn.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
REPORT_DIR = ROOT / "data" / "reports"
CLEANED = PROCESSED_DIR / "telco_customer_churn_cleaned.csv"


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(SOURCE)
    initial_rows = len(df)

    blank_mask = df["TotalCharges"].astype(str).str.strip().eq("")
    blank_tenure = df.loc[blank_mask, "tenure"].tolist()
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")

    # These 11 records all have tenure=0, so $0 accurately represents no billed period.
    # Any future blank/invalid value is handled by the median to avoid silent row deletion.
    tenure_zero_mask = blank_mask & df["tenure"].eq(0)
    df.loc[tenure_zero_mask, "TotalCharges"] = 0.0
    remaining_mask = df["TotalCharges"].isna()
    median_total_charges = df["TotalCharges"].dropna().median()
    df.loc[remaining_mask, "TotalCharges"] = median_total_charges

    if df["customerID"].duplicated().any():
        raise ValueError("Duplicate customer IDs found; cleaning stopped.")
    if df.duplicated().any():
        raise ValueError("Duplicate rows found; cleaning stopped.")
    if df.isna().any().any():
        raise ValueError("Unexpected missing values remain after cleaning.")

    df.to_csv(CLEANED, index=False)

    report = {
        "source_rows": initial_rows,
        "cleaned_rows": int(len(df)),
        "rows_deleted": 0,
        "blank_total_charges_found": int(blank_mask.sum()),
        "blank_total_charges_tenure_values": sorted(set(blank_tenure)),
        "blank_zero_tenure_values_set_to": 0.0,
        "remaining_missing_values_imputed_with_median": float(
            remaining_mask.sum()
        ),
        "median_total_charges_fallback": float(median_total_charges),
        "duplicate_customer_ids": 0,
        "duplicate_rows": 0,
        "cleaned_output": str(CLEANED),
        "original_output_modified": False,
    }
    (REPORT_DIR / "data_cleaning_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
