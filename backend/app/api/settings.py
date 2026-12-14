import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.database.session import get_db
from app.models.entities import ApplicationSetting, User


router = APIRouter(prefix="/api/settings", tags=["Settings"])
DEFAULT_THRESHOLDS = {"low": 0.30, "high": 0.60}


class RiskThresholdUpdate(BaseModel):
    low: float = Field(ge=0, le=1)
    high: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def thresholds_in_order(self):
        if self.low >= self.high:
            raise ValueError("The low-risk threshold must be lower than the high-risk threshold")
        return self


def current_thresholds(db: Session) -> dict:
    setting = db.query(ApplicationSetting).filter(
        ApplicationSetting.key == "risk_thresholds"
    ).first()
    return json.loads(setting.value) if setting else DEFAULT_THRESHOLDS.copy()


@router.get("/risk-thresholds")
def get_risk_thresholds(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return current_thresholds(db)


@router.put("/risk-thresholds")
def update_risk_thresholds(
    payload: RiskThresholdUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator role is required")
    setting = db.query(ApplicationSetting).filter(
        ApplicationSetting.key == "risk_thresholds"
    ).first()
    if setting is None:
        setting = ApplicationSetting(key="risk_thresholds", value=payload.model_dump_json())
        db.add(setting)
    else:
        setting.value = payload.model_dump_json()
    db.commit()
    return payload.model_dump()
