from fastapi import APIRouter, Depends
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database.session import get_db
from app.models.entities import Customer, Prediction


router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary")
def summary(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    total = db.query(func.count(Customer.id)).scalar() or 0
    churned = db.query(func.count(Customer.id)).filter(Customer.historical_churn == "Yes").scalar() or 0
    retained = db.query(func.count(Customer.id)).filter(Customer.historical_churn == "No").scalar() or 0
    labeled = churned + retained
    avg_monthly = db.query(func.avg(Customer.monthly_charges)).scalar()
    latest = (
        db.query(Prediction.customer_id, func.max(Prediction.id).label("latest_id"))
        .group_by(Prediction.customer_id)
        .subquery()
    )
    high_risk = (
        db.query(func.count(Prediction.id))
        .join(latest, Prediction.id == latest.c.latest_id)
        .filter(Prediction.risk_category == "High")
        .scalar()
        or 0
    )
    return {
        "total_customers": total,
        "historical_churned_customers": churned,
        "historical_churn_rate": round(churned / labeled * 100, 2) if labeled else 0,
        "retained_customers": retained,
        "average_monthly_charges": round(float(avg_monthly or 0), 2),
        "historical_monthly_charges_for_churned": round(
            float(db.query(func.sum(Customer.monthly_charges)).filter(Customer.historical_churn == "Yes").scalar() or 0),
            2,
        ),
        "high_risk_customers": high_risk,
    }


@router.get("/churn-trends")
def churn_trends(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    rows = db.query(
        Customer.contract,
        func.count(Customer.id),
        func.sum(case((Customer.historical_churn == "Yes", 1), else_=0)),
    ).filter(Customer.historical_churn.isnot(None)).group_by(Customer.contract).all()
    return [
        {"contract": contract or "Unknown", "customers": int(count),
         "churned": int(churned or 0),
         "churn_rate": round((churned or 0) / count * 100, 2)}
        for contract, count, churned in rows
    ]


@router.get("/churn-by-contract")
def churn_by_contract(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    return churn_trends(db, _)


@router.get("/churn-by-payment")
def churn_by_payment(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    rows = db.query(
        Customer.payment_method,
        func.count(Customer.id),
        func.sum(case((Customer.historical_churn == "Yes", 1), else_=0)),
    ).filter(Customer.historical_churn.isnot(None)).group_by(Customer.payment_method).all()
    return [
        {"payment_method": method or "Unknown", "customers": int(count),
         "churned": int(churned or 0),
         "churn_rate": round((churned or 0) / count * 100, 2)}
        for method, count, churned in rows
    ]


@router.get("/revenue-at-risk")
def revenue_at_risk(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    latest_ids = (
        db.query(Prediction.customer_id, func.max(Prediction.id).label("latest_id"))
        .group_by(Prediction.customer_id)
        .subquery()
    )
    latest = (
        db.query(Prediction)
        .join(latest_ids, Prediction.id == latest_ids.c.latest_id)
        .filter(Prediction.risk_category == "High")
        .all()
    )
    return {
        "high_risk_records": len(latest),
        "probability_weighted_monthly_revenue": sum(
            (prediction.customer.monthly_charges * prediction.probability)
            if prediction.customer else 0
            for prediction in latest
        ),
    }


def grouped_churn(db: Session, field, label: str):
    rows = db.query(
        field,
        func.count(Customer.id),
        func.sum(case((Customer.historical_churn == "Yes", 1), else_=0)),
    ).filter(Customer.historical_churn.isnot(None)).group_by(field).all()
    return [
        {
            label: key or "Unknown",
            "customers": int(count),
            "churned": int(churned or 0),
            "churn_rate": round((churned or 0) / count * 100, 2) if count else 0,
        }
        for key, count, churned in rows
    ]


@router.get("/churn-by-internet-service")
def churn_by_internet_service(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    return grouped_churn(db, Customer.internet_service, "internet_service")


@router.get("/churn-by-tech-support")
def churn_by_tech_support(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    return grouped_churn(db, Customer.tech_support, "tech_support")


@router.get("/churn-by-online-security")
def churn_by_online_security(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    return grouped_churn(db, Customer.online_security, "online_security")


@router.get("/churn-by-tenure")
def churn_by_tenure(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    tenure_group = case(
        (Customer.tenure < 12, "0-11 months"),
        (Customer.tenure < 24, "12-23 months"),
        (Customer.tenure < 48, "24-47 months"),
        else_="48+ months",
    )
    return grouped_churn(db, tenure_group, "tenure_group")


@router.get("/churn-by-monthly-charges")
def churn_by_monthly_charges(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    charge_group = case(
        (Customer.monthly_charges < 35, "Under $35"),
        (Customer.monthly_charges < 70, "$35-$69.99"),
        (Customer.monthly_charges < 100, "$70-$99.99"),
        else_="$100+",
    )
    return grouped_churn(db, charge_group, "charge_group")


@router.get("/churn-by-service-combination")
def churn_by_service_combination(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    service_group = Customer.internet_service + " / " + Customer.tech_support
    return grouped_churn(db, service_group, "service_combination")
