from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database.session import get_db
from app.models.entities import Customer, CustomerCampaign, Prediction, RetentionCampaign
from app.schemas.dtos import CampaignAssignment, CampaignCreate, CampaignUpdate


router = APIRouter(prefix="/api", tags=["Retention"])


@router.get("/retention/high-risk")
def high_risk(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    latest = (
        db.query(Prediction.customer_id, func.max(Prediction.id).label("latest_id"))
        .filter(Prediction.customer_id.isnot(None))
        .group_by(Prediction.customer_id)
        .subquery()
    )
    predictions = (
        db.query(Prediction)
        .join(latest, Prediction.id == latest.c.latest_id)
        .filter(Prediction.risk_category == "High")
        .order_by(Prediction.probability.desc())
        .all()
    )
    return [
        {
            "prediction_id": item.id,
            "customer_id": item.customer_id,
            "probability": item.probability,
            "risk_category": item.risk_category,
            "tenure": item.customer.tenure if item.customer else None,
            "contract": item.customer.contract if item.customer else None,
            "monthly_charges": item.customer.monthly_charges if item.customer else None,
        }
        for item in predictions
    ]


@router.get("/retention/recommendations")
def recommendations(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    latest = (
        db.query(Prediction.customer_id, func.max(Prediction.id).label("latest_id"))
        .filter(Prediction.customer_id.isnot(None))
        .group_by(Prediction.customer_id)
        .subquery()
    )
    predictions = (
        db.query(Prediction)
        .join(latest, Prediction.id == latest.c.latest_id)
        .filter(Prediction.risk_category == "High")
        .all()
    )
    result = []
    for item in predictions:
        if not item.customer:
            continue
        customer = item.customer
        actions = []
        if customer.contract == "Month-to-month":
            actions.append("Review suitable longer-term contract options.")
        if customer.tenure < 12:
            actions.append("Offer onboarding assistance.")
        if customer.monthly_charges >= 80:
            actions.append("Review billing or plan suitability.")
        if customer.tech_support == "No":
            actions.append("Suggest a proactive support outreach.")
        result.append({"customer_id": customer.customer_id, "recommendations": actions})
    return result


@router.post("/retention/campaigns", status_code=201)
def create_campaign(
    payload: CampaignCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    campaign = RetentionCampaign(
        name=payload.name,
        description=payload.description,
        status=payload.status,
        created_by=current_user.id,
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


@router.get("/retention/campaigns")
def list_campaigns(db: Session = Depends(get_db), _: object = Depends(get_current_user)):
    return db.query(RetentionCampaign).order_by(RetentionCampaign.created_at.desc()).all()


@router.patch("/retention/campaigns/{campaign_id}")
def update_campaign(
    campaign_id: int,
    payload: CampaignUpdate,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    campaign = db.query(RetentionCampaign).filter(RetentionCampaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(campaign, field, value)
    db.commit()
    db.refresh(campaign)
    return campaign


@router.post("/retention/campaigns/{campaign_id}/assignments", status_code=201)
def assign_customer(
    campaign_id: int,
    payload: CampaignAssignment,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    campaign = db.query(RetentionCampaign).filter(RetentionCampaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    if not db.query(Customer.id).filter(Customer.id == payload.customer_id).first():
        raise HTTPException(status_code=404, detail="Customer not found")
    assignment = db.query(CustomerCampaign).filter(
        CustomerCampaign.campaign_id == campaign_id,
        CustomerCampaign.customer_id == payload.customer_id,
    ).first()
    if not assignment:
        assignment = CustomerCampaign(
            campaign_id=campaign_id,
            customer_id=payload.customer_id,
            status=payload.status,
            follow_up_notes=payload.follow_up_notes,
            outcome=payload.outcome,
        )
        db.add(assignment)
    else:
        assignment.status = payload.status
        assignment.follow_up_notes = payload.follow_up_notes
        assignment.outcome = payload.outcome
    db.commit()
    db.refresh(assignment)
    return assignment


@router.get("/retention/campaigns/{campaign_id}/assignments")
def list_assignments(
    campaign_id: int,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_user),
):
    campaign = db.query(RetentionCampaign).filter(RetentionCampaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    assignments = (
        db.query(CustomerCampaign)
        .filter(CustomerCampaign.campaign_id == campaign_id)
        .order_by(CustomerCampaign.created_at.desc())
        .all()
    )
    return [
        {
            "id": item.id,
            "customer_db_id": item.customer_id,
            "customer_id": item.customer.customer_id,
            "status": item.status,
            "follow_up_notes": item.follow_up_notes,
            "outcome": item.outcome,
        }
        for item in assignments
    ]
