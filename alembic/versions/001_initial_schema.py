"""Initial ChurnShield schema"""

from alembic import op
import sqlalchemy as sa


revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(50), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.String(100), nullable=False),
        sa.Column("gender", sa.String(20)),
        sa.Column("senior_citizen", sa.Integer()),
        sa.Column("partner", sa.String(10)),
        sa.Column("dependents", sa.String(10)),
        sa.Column("tenure", sa.Integer(), nullable=False),
        sa.Column("phone_service", sa.String(30)),
        sa.Column("multiple_lines", sa.String(30)),
        sa.Column("internet_service", sa.String(30)),
        sa.Column("online_security", sa.String(40)),
        sa.Column("online_backup", sa.String(40)),
        sa.Column("device_protection", sa.String(40)),
        sa.Column("tech_support", sa.String(40)),
        sa.Column("streaming_tv", sa.String(40)),
        sa.Column("streaming_movies", sa.String(40)),
        sa.Column("contract", sa.String(30)),
        sa.Column("paperless_billing", sa.String(10)),
        sa.Column("payment_method", sa.String(100)),
        sa.Column("monthly_charges", sa.Float(), nullable=False),
        sa.Column("total_charges", sa.Float()),
        sa.Column("historical_churn", sa.String(10)),
        sa.Column("created_at", sa.DateTime()),
        sa.Column("updated_at", sa.DateTime()),
    )
    op.create_index("ix_customers_customer_id", "customers", ["customer_id"], unique=True)

    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_db_id", sa.Integer(), sa.ForeignKey("customers.id", ondelete="CASCADE")),
        sa.Column("customer_id", sa.String(100)),
        sa.Column("probability", sa.Float(), nullable=False),
        sa.Column("risk_category", sa.String(20), nullable=False),
        sa.Column("model_version", sa.String(100), nullable=False),
        sa.Column("prediction_source", sa.String(30), nullable=False),
        sa.Column("features_json", sa.Text()),
        sa.Column("created_at", sa.DateTime()),
    )
    op.create_index("ix_predictions_customer_id", "predictions", ["customer_id"])

    op.create_table(
        "retention_campaigns",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("start_date", sa.DateTime()),
        sa.Column("end_date", sa.DateTime()),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id")),
        sa.Column("created_at", sa.DateTime()),
        sa.Column("updated_at", sa.DateTime()),
    )

    op.create_table(
        "customer_campaigns",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("campaign_id", sa.Integer(), sa.ForeignKey("retention_campaigns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("follow_up_notes", sa.Text()),
        sa.Column("outcome", sa.String(30)),
        sa.Column("updated_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime()),
        sa.UniqueConstraint("customer_id", "campaign_id", name="uq_customer_campaign"),
    )

    op.create_table(
        "model_metrics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("model_version", sa.String(100), nullable=False),
        sa.Column("model_name", sa.String(100), nullable=False),
        sa.Column("accuracy", sa.Float()),
        sa.Column("precision", sa.Float()),
        sa.Column("recall", sa.Float()),
        sa.Column("f1_score", sa.Float()),
        sa.Column("roc_auc", sa.Float()),
        sa.Column("metrics_json", sa.Text()),
        sa.Column("created_at", sa.DateTime()),
    )
    op.create_index("ix_model_metrics_model_version", "model_metrics", ["model_version"], unique=True)

    op.create_table(
        "application_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime()),
    )
    op.create_index("ix_application_settings_key", "application_settings", ["key"], unique=True)
