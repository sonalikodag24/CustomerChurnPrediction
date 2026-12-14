import os
from pathlib import Path
import tempfile
import uuid

test_database = Path(tempfile.gettempdir()) / f"churnshield-test-{uuid.uuid4().hex}.db"
os.environ["CHURNSHIELD_ENV"] = "testing"
os.environ["DATABASE_URL"] = f"sqlite:///{test_database.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-that-is-long-enough-for-tests"

from fastapi.testclient import TestClient

from app.main import app
from app.database.session import Base, engine


def setup_module():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as client:
        pass


def login_headers(client: TestClient) -> dict:
    register = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Analyst",
            "email": "analyst@example.com",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
        },
    )
    assert register.status_code in (200, 201)
    login = client.post(
        "/api/auth/login",
        json={"email": "analyst@example.com", "password": "StrongPass123!"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_register_login_customer_persistence_and_prediction():
    with TestClient(app) as client:
        headers = login_headers(client)

        me = client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        assert client.get("/api/health").json() == {
            "status": "healthy",
            "database": "connected",
            "database_type": "sqlite",
        }

        payload = {
            "customer_id": "TEST-PERSIST-001",
            "gender": "Female",
            "senior_citizen": 0,
            "partner": "Yes",
            "dependents": "No",
            "tenure": 12,
            "phone_service": "Yes",
            "multiple_lines": "No",
            "internet_service": "DSL",
            "online_security": "Yes",
            "online_backup": "No",
            "device_protection": "No",
            "tech_support": "Yes",
            "streaming_tv": "No",
            "streaming_movies": "No",
            "contract": "One year",
            "paperless_billing": "Yes",
            "payment_method": "Mailed check",
            "monthly_charges": 55.5,
            "total_charges": 666.0,
            "historical_churn": None,
        }
        created = client.post("/api/customers", json=payload, headers=headers)
        assert created.status_code == 201

        fetched = client.get("/api/customers/TEST-PERSIST-001", headers=headers)
        assert fetched.status_code == 200
        assert fetched.json()["historical_churn"] is None
        listing = client.get(
            "/api/customers?search=TEST-PERSIST&page=1&page_size=5",
            headers=headers,
        )
        assert listing.status_code == 200
        assert listing.json()["total"] == 1

        updated_payload = dict(payload, tenure=24)
        updated = client.put(
            "/api/customers/TEST-PERSIST-001",
            json=updated_payload,
            headers=headers,
        )
        assert updated.status_code == 200
        assert updated.json()["tenure"] == 24

        prediction = client.post("/api/predictions/single", json=payload, headers=headers)
        assert prediction.status_code == 200
        assert 0 <= prediction.json()["probability"] <= 1
        latest_customer = client.get(
            "/api/customers?search=TEST-PERSIST-001",
            headers=headers,
        )
        assert latest_customer.status_code == 200
        item = latest_customer.json()["items"][0]
        assert item["latest_prediction"]["id"] == prediction.json()["prediction_id"]
        assert item["latest_prediction"]["risk_category"] == prediction.json()["risk_category"]

        risk_filter = client.get(
            f"/api/customers?search=TEST-PERSIST-001&risk_category={prediction.json()['risk_category']}",
            headers=headers,
        )
        assert risk_filter.status_code == 200
        assert risk_filter.json()["total"] == 1
        assert client.get(
            "/api/customers?risk_category=Critical",
            headers=headers,
        ).status_code == 422

        summary = client.get("/api/dashboard/summary", headers=headers)
        assert summary.status_code == 200
        assert summary.json()["total_customers"] == 1

        campaign = client.post(
            "/api/retention/campaigns",
            json={"name": "Test Campaign", "description": "Persistence test", "status": "Draft"},
            headers=headers,
        )
        assert campaign.status_code == 201

        campaign_id = campaign.json()["id"]
        assignment = client.post(
            f"/api/retention/campaigns/{campaign_id}/assignments",
            json={"customer_id": created.json()["id"], "status": "Contacted", "follow_up_notes": "Test"},
            headers=headers,
        )
        assert assignment.status_code == 201
        assert assignment.json()["status"] == "Contacted"
        assert client.get(
            f"/api/retention/campaigns/{campaign_id}/assignments",
            headers=headers,
        ).status_code == 200
        assert client.get("/api/retention/campaigns", headers=headers).status_code == 200
        assert client.patch(
            f"/api/retention/campaigns/{campaign_id}",
            json={"status": "Active"},
            headers=headers,
        ).status_code == 200

        prediction_detail = client.get(
            f"/api/predictions/{prediction.json()['prediction_id']}",
            headers=headers,
        )
        assert prediction_detail.status_code == 200
        assert client.get("/api/predictions", headers=headers).status_code == 200
        assert client.get("/api/predictions/model-info", headers=headers).status_code == 200
        assert client.get("/api/predictions/evaluation", headers=headers).status_code == 200

        for endpoint in (
            "churn-trends",
            "churn-by-contract",
            "churn-by-payment",
            "revenue-at-risk",
            "churn-by-internet-service",
            "churn-by-tech-support",
            "churn-by-online-security",
            "churn-by-tenure",
            "churn-by-monthly-charges",
            "churn-by-service-combination",
        ):
            assert client.get(f"/api/dashboard/{endpoint}", headers=headers).status_code == 200

        assert client.get("/api/retention/high-risk", headers=headers).status_code == 200
        assert client.get("/api/retention/recommendations", headers=headers).status_code == 200
        thresholds = client.get("/api/settings/risk-thresholds", headers=headers)
        assert thresholds.status_code == 200
        assert thresholds.json() == {"low": 0.3, "high": 0.6}
        assert client.put(
            "/api/settings/risk-thresholds",
            json={"low": 0.25, "high": 0.65},
            headers=headers,
        ).status_code == 403

        csv_export = client.get("/api/reports/export/customers", headers=headers)
        assert csv_export.status_code == 200
        assert "TEST-PERSIST-001" in csv_export.text

        xlsx_export = client.get(
            "/api/reports/export/customers?format=xlsx", headers=headers
        )
        assert xlsx_export.status_code == 200

        profile = client.get(
            "/api/customers/TEST-PERSIST-001/profile",
            headers=headers,
        )
        assert profile.status_code == 200
        assert profile.json()["campaign_history"][0]["assignment_status"] == "Contacted"


def test_protected_routes_require_authentication():
    with TestClient(app) as client:
        assert client.get("/api/customers").status_code == 403
        assert client.get("/api/dashboard/summary").status_code == 403


def test_batch_prediction_does_not_require_churn():
    import io
    import pandas as pd
    from app.ml.predictor import model_loader

    sample_path = Path(__file__).resolve().parents[2] / "data" / "processed" / "telco_customer_churn_cleaned.csv"
    sample = pd.read_csv(sample_path).iloc[:1]
    sample = sample[model_loader.feature_list]
    csv_bytes = sample.to_csv(index=False).encode("utf-8")
    with TestClient(app) as client:
        login = client.post(
            "/api/auth/login",
            json={"email": "analyst@example.com", "password": "StrongPass123!"},
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        response = client.post(
            "/api/predictions/batch",
            files={"file": ("sample.csv", io.BytesIO(csv_bytes), "text/csv")},
            headers=headers,
        )
        assert response.status_code == 200
        assert response.json()["processed"] == 1
        assert response.json()["errors"] == []


def test_batch_invalid_file_has_actionable_response():
    import io

    with TestClient(app) as client:
        login = client.post(
            "/api/auth/login",
            json={"email": "analyst@example.com", "password": "StrongPass123!"},
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        response = client.post(
            "/api/predictions/batch",
            files={"file": ("sample.txt", io.BytesIO(b"not csv"), "text/plain")},
            headers=headers,
        )
        assert response.status_code == 400
        assert response.json()["detail"] == "Only CSV files are accepted"


def test_customer_persists_after_backend_context_restart():
    with TestClient(app) as client:
        login = client.post(
            "/api/auth/login",
            json={"email": "analyst@example.com", "password": "StrongPass123!"},
        )
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        fetched = client.get("/api/customers/TEST-PERSIST-001", headers=headers)
        assert fetched.status_code == 200
        assert fetched.json()["tenure"] == 24
        deleted = client.delete("/api/customers/TEST-PERSIST-001", headers=headers)
        assert deleted.status_code == 204
        missing = client.get("/api/customers/TEST-PERSIST-001", headers=headers)
        assert missing.status_code == 404


def test_dataset_import_skips_existing_customer_ids_without_overwriting(tmp_path, monkeypatch):
    import pandas as pd

    from app.database.session import SessionLocal
    from app.models.entities import Customer
    from app.scripts import import_dataset

    with SessionLocal() as db:
        db.add(
            Customer(
                customer_id="IMPORT-PRESERVE-001",
                tenure=5,
                monthly_charges=9.99,
                historical_churn="No",
            )
        )
        db.commit()

    source = (
        Path(__file__).resolve().parents[2]
        / "data"
        / "processed"
        / "telco_customer_churn_cleaned.csv"
    )
    sample = pd.read_csv(source).iloc[:2].copy()
    sample.loc[sample.index[0], "customerID"] = "IMPORT-PRESERVE-001"
    sample.loc[sample.index[1], "customerID"] = "IMPORT-NEW-001"
    dataset = tmp_path / "cleaned.csv"
    sample.to_csv(dataset, index=False)
    monkeypatch.setattr(import_dataset, "DATASET", dataset)

    import_dataset.main()
    with SessionLocal() as db:
        preserved = db.query(Customer).filter_by(
            customer_id="IMPORT-PRESERVE-001"
        ).one()
        imported = db.query(Customer).filter_by(
            customer_id="IMPORT-NEW-001"
        ).one()
        assert preserved.monthly_charges == 9.99
        assert imported.monthly_charges == sample.iloc[1]["MonthlyCharges"]

    import_dataset.main()
    with SessionLocal() as db:
        assert db.query(Customer).filter_by(
            customer_id="IMPORT-NEW-001"
        ).count() == 1
