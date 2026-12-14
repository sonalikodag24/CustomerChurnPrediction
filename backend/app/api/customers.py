from math import ceil

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database.session import get_db
from app.models.entities import Customer, CustomerCampaign, Prediction
from app.schemas.dtos import CustomerCreate, CustomerResponse, CustomerUpdate


router = APIRouter(prefix="/api/customers", tags=["Customers"])


def customer_payload(payload):
    return {field: getattr(payload, field) for field in CustomerCreate.model_fields}


@router.post("", response_model=CustomerResponse, status_code=201)
def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    if db.query(Customer).filter(Customer.customer_id == payload.customer_id).first():
        raise HTTPException(status_code=409, detail="Customer ID already exists")
    customer = Customer(**customer_payload(payload))
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer


@router.get("")
def list_customers(
    search: str = "",
    contract: str = "",
    payment_method: str = "",
    historical_churn: str = "",
    risk_category: str = "",
    sort: str = "customer_id",
    direction: str = "asc",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    if risk_category not in ("", "Low", "Medium", "High"):
        raise HTTPException(
            status_code=422,
            detail="risk_category must be Low, Medium, High, or empty",
        )
    if direction not in ("asc", "desc"):
        raise HTTPException(status_code=422, detail="direction must be asc or desc")

    latest_predictions = (
        db.query(
            Prediction.customer_db_id.label("customer_db_id"),
            func.max(Prediction.id).label("prediction_id"),
        )
        .filter(Prediction.customer_db_id.isnot(None))
        .group_by(Prediction.customer_db_id)
        .subquery()
    )
    query = (
        db.query(Customer, Prediction)
        .outerjoin(latest_predictions, latest_predictions.c.customer_db_id == Customer.id)
        .outerjoin(Prediction, Prediction.id == latest_predictions.c.prediction_id)
    )
    if search:
        query = query.filter(Customer.customer_id.ilike(f"%{search}%"))
    if contract:
        query = query.filter(Customer.contract == contract)
    if payment_method:
        query = query.filter(Customer.payment_method == payment_method)
    if historical_churn:
        query = query.filter(Customer.historical_churn == historical_churn)
    if risk_category:
        query = query.filter(Prediction.risk_category == risk_category)

    sort_columns = {
        "customer_id": Customer.customer_id,
        "tenure": Customer.tenure,
        "contract": Customer.contract,
        "monthly_charges": Customer.monthly_charges,
        "historical_churn": Customer.historical_churn,
        "risk_category": Prediction.risk_category,
    }
    sort_column = sort_columns.get(sort, Customer.customer_id)
    query = query.order_by(sort_column.desc() if direction == "desc" else sort_column.asc())
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [
            {
                **CustomerResponse.model_validate(customer).model_dump(),
                "latest_prediction": (
                    {
                        "id": prediction.id,
                        "probability": prediction.probability,
                        "risk_category": prediction.risk_category,
                        "model_version": prediction.model_version,
                        "created_at": prediction.created_at,
                    }
                    if prediction
                    else None
                ),
            }
            for customer, prediction in items
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, ceil(total / page_size)),
    }


@router.get("/{customer_id}")
def get_customer(
    customer_id: str,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


@router.get("/{customer_id}/profile")
def customer_profile(
    customer_id: str,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    predictions = (
        db.query(Prediction)
        .filter(Prediction.customer_db_id == customer.id)
        .order_by(Prediction.created_at.desc())
        .all()
    )
    assignments = (
        db.query(CustomerCampaign)
        .filter(CustomerCampaign.customer_id == customer.id)
        .order_by(CustomerCampaign.created_at.desc())
        .all()
    )
    return {
        "customer": customer,
        "predictions": predictions,
        "campaign_history": [
            {
                "campaign_name": item.campaign.name,
                "campaign_status": item.campaign.status,
                "assignment_status": item.status,
                "follow_up_notes": item.follow_up_notes,
                "outcome": item.outcome,
            }
            for item in assignments
        ],
    }


@router.put("/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    for field, value in customer_payload(payload).items():
        setattr(customer, field, value)
    db.commit()
    db.refresh(customer)
    return customer


@router.delete("/{customer_id}", status_code=204)
def delete_customer(
    customer_id: str,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    db.delete(customer)
    db.commit()
