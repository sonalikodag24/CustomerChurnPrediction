import io

import pandas as pd
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database.session import get_db
from app.models.entities import Customer, Prediction, RetentionCampaign


router = APIRouter(prefix="/api/reports/export", tags=["Reports"])


def dataframe_response(df: pd.DataFrame, filename: str, excel: bool = False):
    if excel:
        output = io.BytesIO()
        df.to_excel(output, index=False)
        output.seek(0)
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}.xlsx"},
        )
    output = io.StringIO()
    df.to_csv(output, index=False)
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}.csv"},
    )


@router.get("/customers")
def export_customers(
    format: str = "csv",
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    rows = db.query(Customer).all()
    df = pd.DataFrame([{
        "customer_id": row.customer_id,
        "gender": row.gender,
        "senior_citizen": row.senior_citizen,
        "partner": row.partner,
        "dependents": row.dependents,
        "tenure": row.tenure,
        "contract": row.contract,
        "internet_service": row.internet_service,
        "payment_method": row.payment_method,
        "monthly_charges": row.monthly_charges,
        "total_charges": row.total_charges,
        "historical_churn": row.historical_churn,
    } for row in rows])
    return dataframe_response(df, "customers", format.lower() == "xlsx")


@router.get("/predictions")
def export_predictions(
    format: str = "csv",
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    rows = db.query(Prediction).all()
    df = pd.DataFrame([{
        "prediction_id": row.id,
        "customer_id": row.customer_id,
        "probability": row.probability,
        "risk_category": row.risk_category,
        "model_version": row.model_version,
        "prediction_source": row.prediction_source,
        "timestamp": row.created_at.isoformat(),
    } for row in rows])
    return dataframe_response(df, "predictions", format.lower() == "xlsx")


@router.get("/campaigns")
def export_campaigns(
    format: str = "csv",
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    rows = db.query(RetentionCampaign).all()
    df = pd.DataFrame([{
        "campaign_id": row.id,
        "name": row.name,
        "description": row.description,
        "status": row.status,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    } for row in rows])
    return dataframe_response(df, "campaigns", format.lower() == "xlsx")
