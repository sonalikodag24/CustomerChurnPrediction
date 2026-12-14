import csv
import io
import json

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
import pandas as pd
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database.session import get_db
from app.ml.predictor import model_loader
from app.models.entities import Customer, Prediction
from app.schemas.dtos import CustomerBase
from app.api.settings import current_thresholds


router = APIRouter(prefix="/api/predictions", tags=["Predictions"])
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_BATCH_ROWS = 10000

FEATURE_MAP = {
    "Partner": "partner", "Dependents": "dependents", "tenure": "tenure",
    "PhoneService": "phone_service", "MultipleLines": "multiple_lines",
    "InternetService": "internet_service", "OnlineSecurity": "online_security",
    "OnlineBackup": "online_backup", "DeviceProtection": "device_protection",
    "TechSupport": "tech_support", "StreamingTV": "streaming_tv",
    "StreamingMovies": "streaming_movies", "Contract": "contract",
    "PaperlessBilling": "paperless_billing", "PaymentMethod": "payment_method",
    "MonthlyCharges": "monthly_charges", "TotalCharges": "total_charges",
}


def model_features(payload: CustomerBase) -> dict:
    values = payload.model_dump()
    return {
        feature: values[source]
        for feature, source in FEATURE_MAP.items()
    }


def save_prediction(db: Session, customer_id: str, probability: float, risk: str,
                    source: str, features: dict) -> Prediction:
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    prediction = Prediction(
        customer_db_id=customer.id if customer else None,
        customer_id=customer_id,
        probability=probability,
        risk_category=risk,
        model_version=model_loader.version,
        prediction_source=source,
        features_json=json.dumps(features),
    )
    db.add(prediction)
    db.commit()
    db.refresh(prediction)
    return prediction


@router.post("/single")
def single_prediction(
    payload: CustomerBase,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    features = model_features(payload)
    probability, risk = model_loader.predict(features, current_thresholds(db))
    prediction = save_prediction(
        db, payload.customer_id, probability, risk, "single", features
    )
    suggestions = []
    if risk == "High":
        if features["Contract"] == "Month-to-month":
            suggestions.append("Review suitable longer-term contract options.")
        if features["tenure"] < 12:
            suggestions.append("Offer onboarding assistance.")
        if features["MonthlyCharges"] >= 80:
            suggestions.append("Review billing and plan suitability.")
        if features["TechSupport"] == "No":
            suggestions.append("Suggest a proactive support outreach.")
    return {
        "prediction_id": prediction.id,
        "customer_id": payload.customer_id,
        "probability": probability,
        "risk_category": risk,
        "model_version": model_loader.version,
        "prediction_timestamp": prediction.created_at.isoformat(),
        "retention_suggestions": suggestions,
    }


@router.post("/batch")
async def batch_prediction(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    chunks = []
    total_bytes = 0
    while chunk := await file.read(64 * 1024):
        total_bytes += len(chunk)
        if total_bytes > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=400, detail="CSV file exceeds the 5 MB limit")
        chunks.append(chunk)
    content = b"".join(chunks)
    try:
        text = content.decode("utf-8-sig")
        df = pd.read_csv(io.StringIO(text))
    except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise HTTPException(status_code=400, detail="The uploaded file is not valid CSV") from exc

    required = set(model_loader.feature_list)
    missing = sorted(required - set(df.columns))
    if missing:
        raise HTTPException(status_code=422, detail=f"Missing required columns: {', '.join(missing)}")
    if df.empty:
        raise HTTPException(status_code=422, detail="The CSV contains no prediction rows")
    if len(df) > MAX_BATCH_ROWS:
        raise HTTPException(
            status_code=400,
            detail=f"CSV exceeds the {MAX_BATCH_ROWS:,}-row batch limit",
        )

    results = []
    errors = []
    thresholds = current_thresholds(db)
    for index, row in df.iterrows():
        try:
            features = {}
            for feature in model_loader.feature_list:
                value = row[feature]
                if pd.isna(value) or (isinstance(value, str) and not value.strip()):
                    value = None
                elif isinstance(value, str):
                    value = value.strip()
                if feature in {"tenure", "MonthlyCharges", "TotalCharges"} and value is not None:
                    value = float(value)
                features[feature] = value
            if features["tenure"] is None or features["MonthlyCharges"] is None:
                raise ValueError("tenure and MonthlyCharges are required")
            if not features["tenure"].is_integer():
                raise ValueError("tenure must be a whole number of months")
            features["tenure"] = int(features["tenure"])
            if features["tenure"] < 0 or features["MonthlyCharges"] < 0:
                raise ValueError("tenure and MonthlyCharges must be non-negative")
            if features["TotalCharges"] is not None and features["TotalCharges"] < 0:
                raise ValueError("TotalCharges must be non-negative")
            probability, risk = model_loader.predict(features, thresholds)
            raw_customer_id = row.get("customerID") if "customerID" in df.columns else None
            customer_id = (
                str(raw_customer_id).strip()
                if raw_customer_id is not None and not pd.isna(raw_customer_id) and str(raw_customer_id).strip()
                else f"BATCH-{index + 1}"
            )
            prediction = save_prediction(
                db, customer_id, probability, risk, "batch", features
            )
            results.append({
                "prediction_id": prediction.id,
                "customer_id": customer_id,
                "probability": probability,
                "risk_category": risk,
                "model_version": model_loader.version,
            })
        except Exception as exc:
            db.rollback()
            errors.append({"row": index + 2, "error": str(exc)})

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["prediction_id", "customer_id", "probability", "risk_category", "model_version"])
    writer.writeheader()
    writer.writerows(results)
    return {
        "processed": len(results),
        "errors": errors,
        "predictions": results,
        "download_csv": output.getvalue(),
    }


@router.get("")
def prediction_history(
    risk: str = "",
    source: str = "",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    query = db.query(Prediction)
    if risk:
        query = query.filter(Prediction.risk_category == risk)
    if source:
        query = query.filter(Prediction.prediction_source == source)
    total = query.count()
    items = query.order_by(Prediction.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/model-info")
def model_info(
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    thresholds = current_thresholds(db)
    return {
        "model_version": model_loader.version,
        "feature_list": model_loader.feature_list,
        "risk_thresholds": {
            "low": f"<{thresholds['low']:.2f}",
            "medium": f"{thresholds['low']:.2f}-<{thresholds['high']:.2f}",
            "high": f">={thresholds['high']:.2f}",
        },
        "limitations": "Historical-pattern classification; not a validated 30-day or 90-day forecast.",
    }


@router.get("/evaluation")
def evaluation(_: object = Depends(get_current_user)):
    import json
    from pathlib import Path
    path = Path(__file__).resolve().parents[3] / "machine_learning" / "reports" / "model_evaluation.json"
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/{prediction_id}")
def get_prediction(
    prediction_id: int,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    prediction = db.query(Prediction).filter(Prediction.id == prediction_id).first()
    if not prediction:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return prediction
