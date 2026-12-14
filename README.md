# ChurnShield

ChurnShield is a React and FastAPI application for customer churn analysis, historical-pattern classification, customer management, and retention campaign tracking. **MySQL 8+ is mandatory for normal application use.** SQLite is permitted only for isolated tests when `CHURNSHIELD_ENV=testing` is explicitly set.

## Technology

- Frontend: React 18, Vite, JavaScript, React Router, Tailwind CSS, Recharts, Lucide, Axios, React Hook Form
- Backend: Python 3.12, FastAPI, SQLAlchemy 2, Pydantic 2, PyMySQL, Alembic, python-jose 3.5.0
- Data/ML: Pandas, NumPy, scikit-learn Pipelines, Joblib
- Database: MySQL 8+, database `churnshield_db`
- Tests: Pytest, FastAPI TestClient, Vite production build

## Project layout

```text
WA_Fn-UseC_-Telco-Customer-Churn.csv   Original, read-only source
backend/app/                            API, ORM, auth, ML prediction service
backend/app/scripts/                    Explicit data/model database commands
backend/tests/                          API tests (isolated temporary SQLite)
frontend/src/                            React pages, context, API client, styles
machine_learning/scripts/                Inspection, cleaning, training
machine_learning/models/                 Saved fitted pipeline
machine_learning/reports/                Actual evaluation metrics
data/processed/                          Cleaned dataset
data/reports/                            Dataset inspection and cleaning reports
sql/                                     MySQL analysis scripts
alembic/                                 Database migrations
docs/                                    Project audit and final verification
```

## MySQL installation and database preparation (Windows)

The application does not fall back to SQLite. A MySQL 8+ server must be running and a database account with access to `churnshield_db` must be configured.

### Option A: Use an existing MySQL Server

This session detected a MySQL 8.0.46 server listening on `127.0.0.1:3306`. Obtain the authorized MySQL account details from the existing server administrator; do not guess credentials. If the account/database do not yet exist, connect using the account you administer:

```powershell
mysql.exe -h 127.0.0.1 -P 3306 -u <your_admin_user> -p
```

In the MySQL prompt, create the application database and a least-privilege application account. Replace the angle-bracket placeholders locally with values you choose; do not commit or share the password:

```sql
CREATE DATABASE churnshield_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER '<your_app_user>'@'localhost' IDENTIFIED BY '<your_app_password>';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
  ON churnshield_db.* TO '<your_app_user>'@'localhost';
```

The MySQL command-line client is not currently on this environment's PATH. Install MySQL Shell/Client or use the MySQL Installer if you need to create an account. Do not reset or delete existing data directories.

### Option B: Run MySQL with Docker Compose

Install and start Docker Desktop first. Copy and edit the environment template:

```powershell
cd C:\Users\ADMIN\Desktop\CustomerchurnPredictionProject
Copy-Item .env.example .env
notepad .env
```

Set `DB_HOST=127.0.0.1`, `DB_PORT=3306`, `DB_NAME=churnshield_db`, and choose `DB_USER`, `DB_PASSWORD`, and `MYSQL_ROOT_PASSWORD`. Generate a random JWT secret locally:

```powershell
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$bytes = New-Object byte[] 48
$rng.GetBytes($bytes)
[Convert]::ToBase64String($bytes)
$rng.Dispose()
```

Paste that output as `JWT_SECRET`. The `.env.example` values are placeholders, not usable credentials.

```powershell
docker compose up -d mysql
docker compose ps
```

MySQL data is kept in the named `mysql_data` Docker volume. Do not run `docker compose down -v` if you want to preserve that database. If another server already uses port 3306, resolve that port conflict with the administrator rather than destroying its data.

## Environment configuration

The backend and Alembic load the project-root `.env` file. `DATABASE_URL` can optionally override the `DB_*` values, but must use the `mysql+pymysql://` scheme in normal use. Credentials are URL-escaped by SQLAlchemy when constructed from the individual fields.

Required:

- `DB_HOST`
- `DB_PORT`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `JWT_SECRET` (at least 32 characters outside tests)

`MYSQL_ROOT_PASSWORD` is required only by the Docker Compose MySQL service. Never commit `.env`.

## Backend setup and database migrations

Run these commands from PowerShell:

```powershell
cd C:\Users\ADMIN\Desktop\CustomerchurnPredictionProject
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
cd backend
python -m alembic -c ..\alembic.ini upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Migrations create the application schema. The API verifies that MySQL is reachable and the schema is migrated before serving requests. It does not create tables or import the dataset at startup.

Swagger: http://127.0.0.1:8000/docs  
Health check: http://127.0.0.1:8000/api/health

## Dataset inspection, cleaning, and import

The original CSV stays in the project root and is never edited. To inspect and create a cleaned copy:

```powershell
cd C:\Users\ADMIN\Desktop\CustomerchurnPredictionProject
python machine_learning\scripts\inspect_data.py
python machine_learning\scripts\clean_data.py
```

Inspection and cleaning reports are written under `data/reports/`; cleaned data is under `data/processed/`. Database import is explicit. It adds dataset customer IDs that are not already present and skips matching IDs without changing their existing records, so rerunning it is safe:

```powershell
cd backend
python -m app.scripts.import_dataset
```

Skip this import if you do not want dataset customers in the application. The original source CSV remains unchanged.

## Model training and metrics storage

Training is manual and uses the cleaned data. Prediction requests load the existing fitted Joblib pipeline; they do not train models:

```powershell
cd C:\Users\ADMIN\Desktop\CustomerchurnPredictionProject
python machine_learning\scripts\train_models.py
cd backend
python -m app.scripts.register_model_metrics
```

The saved evaluation report is `machine_learning/reports/model_evaluation.json`. Actual results currently recorded:

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Logistic Regression | 0.7353 | 0.5009 | 0.7807 | 0.6102 | 0.8407 |
| Random Forest | 0.7708 | 0.5509 | 0.7380 | 0.6309 | 0.8409 |

These are results from one reproducible stratified holdout plus five-fold CV on training data. Logistic Regression was selected using the higher mean training-only cross-validation ROC-AUC (0.8461 vs. 0.8446); holdout results were not used for model selection. It also has higher churn recall at the default 0.5 decision threshold. Random Forest has higher test accuracy, precision, and F1. Metrics are not a guarantee of future performance.

## Frontend setup

Open another PowerShell terminal:

```powershell
cd C:\Users\ADMIN\Desktop\CustomerchurnPredictionProject\frontend
npm ci
npm run dev
```

Frontend: http://localhost:5173  
Production build: `npm run build`

## Testing

Backend tests create a new temporary SQLite database under the system temp directory. They do not use or modify the preserved project SQLite files and are not a substitute for MySQL verification.

```powershell
cd C:\Users\ADMIN\Desktop\CustomerchurnPredictionProject\backend
python -m pytest tests\test_api.py -q
cd ..\frontend
npm run build
```

To verify MySQL after configuring credentials, run `python -m alembic -c ..\alembic.ini upgrade head`, start FastAPI, and check `/api/health`. Then add and edit a customer through the frontend and verify it directly in MySQL and after restarting FastAPI.

## API areas

- Authentication: `/api/auth/*`
- Customers/profile: `/api/customers/*`
- Dashboard/analytics: `/api/dashboard/*`
- Predictions: `/api/predictions/*`
- Retention/campaigns: `/api/retention/*`
- Settings: `/api/settings/*`
- Reports: `/api/reports/export/*`

## Limitations

- The Telco dataset describes historical outcomes and does not establish a validated 30-day or 90-day forecast horizon.
- Associations and model feature effects do not prove causation.
- Gender and SeniorCitizen are excluded from model features, but that alone does not establish fairness.
- Registration assigns the analyst role. Risk-threshold writes require an administrator role; promote authorized administrators through a controlled database administration process.
- The frontend currently provides the key dashboard and churn segment charts, not every analytic view described in the original product prompt.
- The current local setup has authenticated to MySQL 8 at `127.0.0.1:3306`, applied Alembic revision `001 (head)`, and verified the application tables. Keep the configured `.env` local and do not commit it. Docker Compose startup remains untested because Docker is unavailable in this environment.
