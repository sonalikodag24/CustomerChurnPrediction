from pathlib import Path
import os

from dotenv import load_dotenv
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")
RUNTIME_ENV = os.getenv("CHURNSHIELD_ENV", "development").lower()


def database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if url:
        if url.startswith("sqlite") and RUNTIME_ENV != "testing":
            raise RuntimeError(
                "SQLite is permitted only with CHURNSHIELD_ENV=testing. "
                "Configure MySQL using .env before starting ChurnShield."
            )
        if not url.startswith(("mysql+pymysql://", "sqlite:///")):
            raise RuntimeError(
                "DATABASE_URL must use mysql+pymysql://. "
                "SQLite is permitted only with CHURNSHIELD_ENV=testing."
            )
        return url

    required = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "MySQL configuration is required. Set "
            + ", ".join(missing)
            + " in the project .env file. Copy .env.example and provide the "
            "credentials configured for your MySQL server. SQLite fallback is disabled."
        )
    try:
        port = int(os.environ["DB_PORT"])
    except ValueError as exc:
        raise RuntimeError("DB_PORT must be an integer.") from exc
    return URL.create(
        "mysql+pymysql",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=port,
        database=os.environ["DB_NAME"],
        query={"charset": "utf8mb4"},
    ).render_as_string(hide_password=False)


JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
CORS_ORIGINS = [
    item.strip()
    for item in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if item.strip()
]


def validate_security_config() -> None:
    if not JWT_SECRET:
        raise RuntimeError("JWT_SECRET must be set in the project .env file.")
    if RUNTIME_ENV != "testing" and len(JWT_SECRET) < 32:
        raise RuntimeError("JWT_SECRET must contain at least 32 characters.")
    if JWT_EXPIRE_MINUTES < 1:
        raise RuntimeError("JWT_EXPIRE_MINUTES must be a positive integer.")
