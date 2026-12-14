from pathlib import Path

import pandas as pd

from app.database.session import SessionLocal
from app.models.entities import Customer


ROOT = Path(__file__).resolve().parents[3]
DATASET = ROOT / "data" / "processed" / "telco_customer_churn_cleaned.csv"


def main() -> None:
    if not DATASET.is_file():
        raise FileNotFoundError(
            f"Cleaned dataset is missing: {DATASET}. Run machine_learning/scripts/clean_data.py first."
        )

    df = pd.read_csv(DATASET)
    if df["customerID"].duplicated().any():
        raise ValueError("The cleaned dataset contains duplicate customer IDs.")
    if df.isna().any().any():
        raise ValueError("The cleaned dataset still contains missing values.")

    db = SessionLocal()
    try:
        existing_ids = {
            customer_id
            for (customer_id,) in db.query(Customer.customer_id).all()
        }
        customers = []
        for row in df.to_dict(orient="records"):
            if row["customerID"] in existing_ids:
                continue
            customers.append(
                Customer(
                    customer_id=row["customerID"],
                    gender=row["gender"],
                    senior_citizen=int(row["SeniorCitizen"]),
                    partner=row["Partner"],
                    dependents=row["Dependents"],
                    tenure=int(row["tenure"]),
                    phone_service=row["PhoneService"],
                    multiple_lines=row["MultipleLines"],
                    internet_service=row["InternetService"],
                    online_security=row["OnlineSecurity"],
                    online_backup=row["OnlineBackup"],
                    device_protection=row["DeviceProtection"],
                    tech_support=row["TechSupport"],
                    streaming_tv=row["StreamingTV"],
                    streaming_movies=row["StreamingMovies"],
                    contract=row["Contract"],
                    paperless_billing=row["PaperlessBilling"],
                    payment_method=row["PaymentMethod"],
                    monthly_charges=float(row["MonthlyCharges"]),
                    total_charges=float(row["TotalCharges"]),
                    historical_churn=row["Churn"],
                )
            )
        db.add_all(customers)
        db.commit()
        skipped = len(existing_ids.intersection(df["customerID"]))
        print(
            f"Imported {len(customers)} customers and skipped {skipped} existing "
            f"customer IDs from {DATASET}."
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
