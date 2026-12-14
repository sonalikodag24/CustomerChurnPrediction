from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.api.auth import router as auth_router
from app.api.customers import router as customers_router
from app.api.dashboard import router as dashboard_router
from app.api.predictions import router as predictions_router
from app.api.reports import router as reports_router
from app.api.retention import router as retention_router
from app.api.settings import router as settings_router
from app.core.config import CORS_ORIGINS
from app.core.config import RUNTIME_ENV, validate_security_config
from app.database.session import Base, engine
from app.models import entities  # noqa: F401


@asynccontextmanager
async def lifespan(_: FastAPI):
    validate_security_config()
    if RUNTIME_ENV == "testing":
        Base.metadata.create_all(bind=engine)
    else:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
                existing_tables = set(inspect(connection).get_table_names())
                if "alembic_version" not in existing_tables:
                    raise RuntimeError(
                        "Database migrations have not been applied. "
                        "Run `alembic -c ..\\alembic.ini upgrade head` from backend/."
                    )
                revision = connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one_or_none()
                if revision is None:
                    raise RuntimeError(
                        "The Alembic version table has no applied revision. "
                        "Run `alembic -c ..\\alembic.ini upgrade head` from backend/."
                    )
        except SQLAlchemyError as exc:
            raise RuntimeError(
                "Unable to connect to the configured MySQL database. "
                "Check DB_HOST, DB_PORT, DB_NAME, DB_USER, and DB_PASSWORD."
            ) from exc
        required_tables = set(Base.metadata.tables)
        missing_tables = sorted(required_tables - existing_tables)
        if missing_tables:
            raise RuntimeError(
                "Database schema is not migrated. Missing tables: "
                + ", ".join(missing_tables)
                + ". Run `alembic -c ..\\alembic.ini upgrade head` from backend/."
            )
    yield


app = FastAPI(
    title="ChurnShield API",
    version="1.0.0",
    description="AI-powered customer churn prediction and retention analytics",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(customers_router)
app.include_router(dashboard_router)
app.include_router(predictions_router)
app.include_router(retention_router)
app.include_router(reports_router)
app.include_router(settings_router)


@app.get("/api/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        from fastapi import HTTPException

        raise HTTPException(status_code=503, detail="Database connection unavailable") from exc
    return {
        "status": "healthy",
        "database": "connected",
        "database_type": engine.dialect.name,
    }
