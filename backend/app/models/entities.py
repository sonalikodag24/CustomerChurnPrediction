from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="analyst")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)


class Customer(Base):
    __tablename__ = "customers"
    id = Column(Integer, primary_key=True)
    customer_id = Column(String(100), unique=True, index=True, nullable=False)
    gender = Column(String(20), nullable=True)
    senior_citizen = Column(Integer, nullable=True)
    partner = Column(String(10), nullable=True)
    dependents = Column(String(10), nullable=True)
    tenure = Column(Integer, nullable=False, default=0)
    phone_service = Column(String(30), nullable=True)
    multiple_lines = Column(String(30), nullable=True)
    internet_service = Column(String(30), nullable=True)
    online_security = Column(String(40), nullable=True)
    online_backup = Column(String(40), nullable=True)
    device_protection = Column(String(40), nullable=True)
    tech_support = Column(String(40), nullable=True)
    streaming_tv = Column(String(40), nullable=True)
    streaming_movies = Column(String(40), nullable=True)
    contract = Column(String(30), nullable=True)
    paperless_billing = Column(String(10), nullable=True)
    payment_method = Column(String(100), nullable=True)
    monthly_charges = Column(Float, nullable=False)
    total_charges = Column(Float, nullable=True)
    historical_churn = Column(String(10), nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    predictions = relationship("Prediction", back_populates="customer", cascade="all, delete-orphan")
    campaign_assignments = relationship("CustomerCampaign", back_populates="customer", cascade="all, delete-orphan")


class Prediction(Base):
    __tablename__ = "predictions"
    id = Column(Integer, primary_key=True)
    customer_db_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=True)
    customer_id = Column(String(100), index=True, nullable=True)
    probability = Column(Float, nullable=False)
    risk_category = Column(String(20), nullable=False)
    model_version = Column(String(100), nullable=False)
    prediction_source = Column(String(30), nullable=False)
    features_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)
    customer = relationship("Customer", back_populates="predictions")


class RetentionCampaign(Base):
    __tablename__ = "retention_campaigns"
    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(20), nullable=False, default="Draft")
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    assignments = relationship("CustomerCampaign", back_populates="campaign", cascade="all, delete-orphan")


class CustomerCampaign(Base):
    __tablename__ = "customer_campaigns"
    id = Column(Integer, primary_key=True)
    customer_id = Column(Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    campaign_id = Column(Integer, ForeignKey("retention_campaigns.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(30), nullable=False, default="Pending")
    follow_up_notes = Column(Text, nullable=True)
    outcome = Column(String(30), nullable=True)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    created_at = Column(DateTime, default=utc_now)
    __table_args__ = (UniqueConstraint("customer_id", "campaign_id", name="uq_customer_campaign"),)
    customer = relationship("Customer", back_populates="campaign_assignments")
    campaign = relationship("RetentionCampaign", back_populates="assignments")


class ModelMetric(Base):
    __tablename__ = "model_metrics"
    id = Column(Integer, primary_key=True)
    model_version = Column(String(100), unique=True, nullable=False)
    model_name = Column(String(100), nullable=False)
    accuracy = Column(Float, nullable=True)
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    roc_auc = Column(Float, nullable=True)
    metrics_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)


class ApplicationSetting(Base):
    __tablename__ = "application_settings"
    id = Column(Integer, primary_key=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
