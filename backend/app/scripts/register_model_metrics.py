import json
from pathlib import Path

from app.database.session import SessionLocal
from app.ml.predictor import model_loader
from app.models.entities import ModelMetric


ROOT = Path(__file__).resolve().parents[3]
REPORT = ROOT / "machine_learning" / "reports" / "model_evaluation.json"


def main() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    metrics = report["model_comparison"][model_loader.bundle["model_name"]]
    db = SessionLocal()
    try:
        existing = db.query(ModelMetric).filter(
            ModelMetric.model_version == model_loader.version
        ).first()
        values = {
            "model_version": model_loader.version,
            "model_name": model_loader.bundle["model_name"],
            "accuracy": metrics["accuracy"],
            "precision": metrics["precision"],
            "recall": metrics["recall"],
            "f1_score": metrics["f1_score"],
            "roc_auc": metrics["roc_auc"],
            "metrics_json": json.dumps(metrics),
        }
        if existing:
            for key, value in values.items():
                setattr(existing, key, value)
        else:
            db.add(ModelMetric(**values))
        db.commit()
        print(f"Stored metrics for model {model_loader.version}.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
