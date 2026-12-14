# ChurnShield Project Audit

**Audit date:** 2026-12-10  
**Scope:** Existing project source, configuration, test/build artifacts, current local MySQL listener, and original root CSV. This is a code and environment audit, not a MySQL persistence certification.

## Status definitions

- **COMPLETED AND TESTED** — behavior was executed and passed a relevant test.
- **IMPLEMENTED BUT NOT TESTED** — source implementation exists, but no suitable verification was run.
- **PARTIALLY IMPLEMENTED** — only part of the stated feature is present or important behavior is missing.
- **NOT IMPLEMENTED** — no functional implementation was found.
- **BLOCKED BY ENVIRONMENT** — project support exists, but an external prerequisite prevents actual verification.

## Inventory

- Root: original CSV, SQLite database files, `.env.example`, `.gitignore`, Alembic config, Docker Compose, README.
- `backend/`: FastAPI application modules, requirements, Dockerfile, and a small API test suite.
- `frontend/`: Vite/React app, package manifest/lockfile, source pages, installed dependencies and previous build output.
- `machine_learning/`: inspection, cleaning, training scripts and a saved fitted Joblib model.
- `data/`: cleaned CSV and generated inspection/cleaning reports.
- `sql/`: schema starter plus data-quality, churn, advanced and dashboard query files.
- `alembic/`: environment and one initial schema revision.
- `docs/`: no audit documentation existed before this report.
- `frontend/node_modules/`, `frontend/dist/`, Python caches, `churnshield.db`, and `churnshield_test.db` are generated/existing data; preserve them.
- No Git repository metadata was present.

## Baseline feature audit

The following table records the state found before this audit's remediation changes.

| Area | Status | Evidence / gap |
|---|---|---|
| Original CSV location and inspection | COMPLETED AND TESTED | Correct root filename; inspection scripts read from project root. |
| CSV cleaning and source preservation | COMPLETED AND TESTED | 7,043 rows retained; 11 zero-tenure blank charges handled; cleaned output and quality report exist. Source SHA-256 observed as `88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a`. |
| Dataset import behavior | PARTIALLY IMPLEMENTED | FastAPI startup imports the original CSV automatically when the customers table is empty; import is not an explicit one-time operation. |
| Model pipelines and evaluation | COMPLETED AND TESTED | Logistic Regression and Random Forest are trained and compared; stratified split, preprocessing, five-fold CV, metrics, and artifact loading were verified. |
| Model feature/leakage controls | COMPLETED AND TESTED | `customerID`, `Churn`, `gender`, and `SeniorCitizen` are excluded from model inputs. |
| Model selection/metrics reporting | COMPLETED AND TESTED | Actual test metrics are in `machine_learning/reports/model_evaluation.json`; Random Forest selected by ROC-AUC. |
| MySQL as mandatory runtime database | PARTIALLY IMPLEMENTED | PyMySQL and URL configuration exist, but missing configuration silently selects a root SQLite file. MySQL server handshake is available on localhost:3306; no DB credentials are configured. |
| Database schema lifecycle | PARTIALLY IMPLEMENTED | SQLAlchemy models and an initial migration exist, but FastAPI calls `create_all()` at startup instead of requiring migrations. |
| Alembic migration coverage | IMPLEMENTED BUT NOT TESTED | One initial revision defines the requested tables. It has not been applied to MySQL; the server account/database access is unconfigured. |
| MySQL persistence volume/health | IMPLEMENTED BUT NOT TESTED | Compose declares a named volume and a `mysqladmin ping` health check; Docker CLI is unavailable, so Compose was not started. |
| SQLite preservation | COMPLETED AND TESTED | Existing `churnshield.db` and `churnshield_test.db` are present. They have not been deleted. |
| User registration/login/JWT | COMPLETED AND TESTED | Existing API tests exercised registration, login and `/me` with SQLite. Passwords use bcrypt. |
| Customer API CRUD | PARTIALLY IMPLEMENTED | Create/list/get/update/delete routes exist. Existing tests cover create/get/update only; delete and real MySQL persistence were not covered. |
| Customer frontend management | PARTIALLY IMPLEMENTED | Add/edit/delete confirmation and customer-ID search/contract filter exist. UI omits most fields, payment/churn filters, pagination controls, and customer profile page. |
| Dashboard analytics | PARTIALLY IMPLEMENTED | Summary, contract and payment aggregations are API-backed. UI has three charts; other requested segment charts and data-backed errors/loading are missing. |
| Individual predictions | IMPLEMENTED BUT NOT TESTED | API and UI submit a prediction using the saved pipeline, but no standalone endpoint test had run at audit time. |
| Batch predictions | PARTIALLY IMPLEMENTED | CSV endpoint and download response exist; no batch test, no row-count limit, and row validation/error recovery need strengthening. Churn is not required by the endpoint. |
| Prediction history/detail | PARTIALLY IMPLEMENTED | History list and model info/evaluation routes exist; prediction-by-ID route is missing. |
| Retention recommendations | PARTIALLY IMPLEMENTED | Rules are implemented and backed by saved predictions; UI does not assign customers to campaigns. |
| Campaign management | PARTIALLY IMPLEMENTED | Create/list/status update/assignment API exist. UI lacks assignment/follow-up/outcome workflows and campaign metrics. |
| Reports | PARTIALLY IMPLEMENTED | CSV and XLSX are supported in backend; frontend exposes only CSV for customers, predictions and campaigns. |
| Settings | PARTIALLY IMPLEMENTED | Displays profile/model values. Risk-threshold configuration and database status are not implemented. |
| Authentication pages and navigation | IMPLEMENTED BUT NOT TESTED | Login/register and protected routes exist. Browser-level navigation and form UX were not tested. |
| Customer profile page | NOT IMPLEMENTED | No profile route/component was found. |
| Analytics breadth and filters | NOT IMPLEMENTED | Tenure/service/charge/segment analytics and interactive filters are absent. |
| Backend endpoint test coverage | PARTIALLY IMPLEMENTED | Two SQLite tests passed, but they do not cover the full route set. |
| Frontend production build | COMPLETED AND TESTED | `npm run build` passed using Rollup WASM due Windows application-control blocking its native module. |
| Frontend interaction/responsive browser test | IMPLEMENTED BUT NOT TESTED | CSS and controls exist; browser automation/visual testing has not been run. |
| Security controls | PARTIALLY IMPLEMENTED | bcrypt, JWT, protected routers, ORM, and a 5 MB CSV limit exist. JWT has a hardcoded development fallback; file size is checked after reading the whole upload; authorization roles are not enforced. |
| Documentation | PARTIALLY IMPLEMENTED | README exists but instructs SQLite runtime and incorrectly implies MySQL can be verified; dataset import and migration process need clarification. |
| Required docs tree | PARTIALLY IMPLEMENTED | `docs/` was absent before this report. |

## Dataset inspection results

- Filename: `WA_Fn-UseC_-Telco-Customer-Churn.csv` at project root.
- Encoding: ASCII-compatible UTF-8/ASCII; file size 977,501 bytes.
- Shape: 7,043 rows x 21 columns.
- Pandas reports no NA values because the 11 `TotalCharges` blanks are whitespace strings; 11 values are nonnumeric before cleaning.
- Duplicate full rows: 0. Duplicate `customerID`: 0.
- Target: `No` 5,174; `Yes` 1,869; historical churn 26.54%.
- Numeric source dtypes: `SeniorCitizen` int64, `tenure` int64, `MonthlyCharges` float64. `TotalCharges` is object and needs numeric conversion.
- Ranges: tenure 0–72; monthly charges 18.25–118.75; valid numeric total charges 18.8–8,684.8.
- The 11 blank `TotalCharges` records all have tenure 0.
- Source checksum recorded above; cleaning and training scripts use a root-relative source path and do not write to the source file.

## Current status after remediation

| Feature | Current status | Verification / remaining issue |
|---|---|---|
| Strict MySQL runtime configuration | COMPLETED AND TESTED | Missing DB settings fail with an explicit error; SQLite cannot be selected outside `CHURNSHIELD_ENV=testing`. |
| No startup schema creation or source import | COMPLETED AND TESTED | Production lifespan now checks connectivity, Alembic revision, and required tables. Dataset loading is a separate command. |
| Explicit cleaned-data importer | COMPLETED AND TESTED | Importer appends only customer IDs absent from MySQL, skips existing IDs without updating them, and is safe to rerun. Regression test verifies no-overwrite behavior; 7,043 dataset rows imported. |
| Alembic schema coverage | COMPLETED AND TESTED | Online MySQL upgrade applied revision `001 (head)`; all seven application tables plus `alembic_version` and schema keys/indexes verified. |
| MySQL server availability | COMPLETED AND TESTED | Authenticated connection to MySQL 8.x at `127.0.0.1:3306`, database `churnshield_db`; FastAPI health reports `database_type=mysql`. |
| Persistent Docker volume and health check | IMPLEMENTED BUT NOT TESTED | Compose declares named `mysql_data` and authenticated health check; Docker CLI is absent. |
| Customer CRUD/pagination/filter API | COMPLETED AND TESTED | API tests cover create, list/search, read, update, and delete against isolated test DB. |
| Prediction history detail and batch validation | COMPLETED AND TESTED | Tests cover single/batch, batch CSV without Churn, invalid extension, history, model info, evaluation, and prediction detail. |
| Analytics API | COMPLETED AND TESTED | Contract, payment, tenure, internet, support, security, charge, service combination, and revenue routes execute in tests. |
| Campaign API/profile history | COMPLETED AND TESTED | Tests create campaign, assign customer, list assignments, update status, and verify profile history. |
| Report exports | COMPLETED AND TESTED | Customer, prediction and campaign CSV/XLSX exports returned non-empty 200 responses against live MySQL. |
| Admin-configurable risk thresholds | PARTIALLY IMPLEMENTED | Database-backed defaults and admin-only update route exist. Analyst access denial is tested; admin update not tested because no admin fixture is configured. |
| React profile, customer filters/pagination, campaign assignment, exports | COMPLETED AND TESTED (SMOKE TEST) | Live MySQL browser navigation, customer refresh and prediction individual/batch UI were exercised. API filter, campaign and export flows passed; no browser console errors after prediction UI fix. |
| Full UI persistence against MySQL | COMPLETED AND TESTED | Customer created and edited through the frontend; remained after page refresh, backend restart, logout and login. |
| Full backend suite | COMPLETED AND TESTED | Six API tests pass against isolated test-only SQLite with no warnings after upgrading `python-jose` to 3.5.0; live MySQL API checks separately passed. |
| Frontend production build | COMPLETED AND TESTED | Route lazy loading and Suspense; final Vite build passed with 2,079 modules and no chunk over 500 kB. |
| Actual dataset in MySQL | COMPLETED AND TESTED | All 7,043 cleaned Telco IDs are present, with zero missing IDs or field mismatches; target distribution matches source. |
| Dashboard metrics against MySQL | COMPLETED AND TESTED | All six summary values matched direct SQL aggregates; historical label counts and latest predicted risk are distinctly represented. |
| Local development CORS | COMPLETED AND TESTED | Defaults allow both `localhost:5173` and `127.0.0.1:5173`; a Vite-origin preflight passed. |
| Database status display | COMPLETED AND TESTED | Health and Settings both reported MySQL while connected to `churnshield_db`. |

## MySQL environment finding

A project-root `.env` is configured and ignored. SQLAlchemy/PyMySQL authenticated to `churnshield_db` on `127.0.0.1:3306`; Alembic revision `001 (head)` is active. The Docker and MySQL CLI are unavailable, but were not needed for setup or verification. Secrets were not printed.

## Remediation completed in this audit

- Runtime config is MySQL-only outside explicit test mode; JWT secrets have no production fallback.
- Removed startup `create_all()` and automatic CSV import. Startup verifies the configured DB and migrated schema.
- Added an explicit, rerunnable cleaned-data import command that appends missing customer IDs and never overwrites existing customer rows.
- Added model-metrics registration command and database-backed admin risk thresholds.
- Added missing customer profile and prediction detail endpoints, analytics aggregations, campaign assignment listing, latest-risk deduplication, and safe bounded batch parsing.
- Expanded customer, campaign, reports, analytics, and settings frontend workflows.
- Allowed both common local Vite origins in default CORS settings and made the database status display reflect the configured SQLAlchemy dialect.
- Fixed Alembic config and verified online MySQL migrations and schema metadata.
- Loaded and compared all 7,043 cleaned Telco dataset records against MySQL without changing pre-existing QA records or the root CSV.
- Fixed a browser crash after individual prediction (`toLower()` changed to `toLowerCase()`) and verified the individual and batch UI flows.
- Updated README with MySQL-first Windows setup.

## Remaining priorities

1. Administrator-only risk threshold updates remain unverified with a real admin account.
2. Docker Compose service startup was not tested because Docker is unavailable.
3. Keep the configured `.env` local and never commit or share it.

## Continuation audit — 2026-12-10

The current state was rechecked after the prior audit. No Git metadata is present, so current implementation state was assessed from the source, reports, live services, MySQL, and fresh test/build results rather than a Git diff.

| Area | Current status | Fresh evidence |
|---|---|---|
| Project structure and local processes | COMPLETED AND TESTED | Existing backend, frontend, ML, data, SQL, Alembic and docs trees were present. Existing Vite and FastAPI servers were identified; FastAPI was restarted and health returned MySQL. |
| Original CSV | COMPLETED AND TESTED | Root CSV remains 7,043 x 21 and 977,501 bytes; SHA-256 matches the recorded original. |
| MySQL dataset/application records | COMPLETED AND TESTED | Dataset comparison remains 7,043 matched IDs/fields. Current table totals after QA tests: 7,046 customers, 8 predictions, 2 campaigns, 1 assignment. |
| Active database and schema | COMPLETED AND TESTED | Runtime dialect `mysql`, URL scheme `mysql+pymysql`, database `churnshield_db`; Alembic `001 (head)`; seven app tables plus version table present. |
| Model metadata persistence | COMPLETED AND TESTED | Follow-up query found `model_metrics` empty. Ran the existing model-metrics registration script from the saved artifact/report; verified one actual logistic-regression metrics row. |
| Dashboard aggregation | COMPLETED AND TESTED | Historical contract/payment groups and latest-prediction revenue-at-risk matched direct MySQL calculations. |
| Batch validation | COMPLETED AND TESTED | Missing-feature CSV returned 422 and created no prediction. Valid two-row CSV without `Churn` had passed previous live API/UI verification. |
| Customer profile/search/sort | COMPLETED AND TESTED | Identified customer remained visible after backend restart and browser refresh; profile rendered; API sort by tenure descending passed. |
| Retention/campaign interface | COMPLETED AND TESTED | Two saved high-risk recommendations rendered. Browser campaign create returned 201 and listed the QA campaign; existing assignment displayed from MySQL. |
| Report exports | COMPLETED AND TESTED | All customer, prediction and campaign CSV/XLSX responses parsed to the corresponding current MySQL row counts. Browser button triggered HTTP 200; actual file receipt was not confirmed by the integrated browser. |
| Auth/password handling | COMPLETED AND TESTED | Login succeeded; stored QA account uses bcrypt and verifier passed. Current database has two analyst users and no admin. |
| Backend regression tests | COMPLETED AND TESTED | Fresh `pytest tests\test_api.py -q`: 6 passed. |
| Frontend production build | COMPLETED AND TESTED | Fresh Vite build passed; 2,079 modules; maximum chunk 391.40 kB; no >500 kB warning. |
| Frontend navigation/runtime | COMPLETED AND TESTED | Eight primary routes returned 200; zero console/page errors, failed requests or HTTP error responses in the route smoke test. |
| Docker startup | IMPLEMENTED BUT NOT TESTED | Docker remains unavailable; no Compose run is claimed. |
| Administrator-only risk update | IMPLEMENTED BUT NOT TESTED | No admin account exists in the current DB; role protections were not bypassed. |
| Exhaustive UX, responsive and browser download checks | PARTIALLY IMPLEMENTED | Representative UI interactions and a 390 px Settings smoke test passed; exhaustive controls, device coverage and actual download receipt remain unverified. |

The earlier “baseline feature audit” intentionally records pre-remediation findings; it is historical and should not be read as the present status. The latest status is in this continuation section and `docs/REMAINING_WORK_CHECKLIST.md`.

## UI/UX redesign audit — 2026-12-10

The existing React/FastAPI application was redesigned in place. The customer page now presents database-backed summary cards, contract/payment/historical-outcome/predicted-risk filters, sorting and pagination, readable labels, risk/history badges, and mobile customer cards. Customer names are not stored in the IBM Telco source/schema, so the UI uses “Unnamed Customer” rather than inventing names. Historical churn remains separate from the latest saved prediction.

The dashboard uses live summary/analytics/revenue-at-risk endpoints and labels the revenue figure as probability-weighted monthly charges. The shared layout has responsive mobile navigation and a working desktop collapse control. Customer profiles expose prediction/history/recommendation information from saved API data. The Add Customer form is sectioned and explains that a new customer's historical churn is not inferred.

| Area | Status | Evidence from this continuation | Remaining issue |
|---|---|---|---|
| Frontend build and route splitting | COMPLETED AND TESTED | `npm run build` succeeded with 2,080 modules; maximum chunk 391.40 kB; no large-chunk warning. | Continue monitoring bundle size. |
| Backend regression suite | COMPLETED AND TESTED | `python -m pytest tests\test_api.py -q`: 6 passed. | Test database is isolated SQLite, not MySQL. |
| Active API/database | COMPLETED AND TESTED | Restarted FastAPI; `/api/health` returned connected MySQL; Alembic current is `001 (head)`. | None observed. |
| Latest prediction enrichment/risk filter | COMPLETED AND TESTED | Authenticated UI filter returned HTTP 200 with exactly 2 saved High-risk rows after restart. | None observed. |
| Dashboard and major routes | COMPLETED AND TESTED (SMOKE TEST) | Dashboard showed actual MySQL counts and eight primary navigation routes rendered; no browser console/page errors or failed requests captured. | Not exhaustive control-by-control or cross-device QA. |
| Responsive navigation | COMPLETED AND TESTED (SMOKE TEST) | Mobile drawer opened without horizontal overflow at the tested viewport; desktop sidebar collapsed and expanded. | Other page/device combinations remain untested. |
| Add-customer modal and MySQL persistence | COMPLETED AND TESTED | User authorized a clearly labeled QA record. Submitted it through the redesigned frontend; HTTP 201, success notification, and direct MySQL row verification. Customer remained visible after browser refresh and FastAPI restart. | QA row `CHURNSHIELD-QA-REDESIGN-20261210-01` is intentionally retained; it is synthetic test data, not a real customer. |
| New-customer profile and model prediction | COMPLETED AND TESTED | Opened the QA customer profile; used Predict churn; verified the saved pipeline response and linked MySQL prediction after backend restart. | Probability 0.522367 / Medium from model `churnshield-20261210T095521Z`; this is a QA inference, not an evaluation result. Historical outcome stayed NULL. |
| Expired-token recovery | COMPLETED AND TESTED | Invalid test JWT caused `/api/auth/me` to return 401; response interceptor removed the token and protected-route handling rendered `/login`. Full reload then had no page errors. | Actual password login was not repeated because no password was available. |
| Administrator-only threshold update | NOT TESTED | Read current user-role counts only; all 3 users are analysts and no administrator role exists. | Retest only with an authorized admin account. |
| Direct MySQL snapshot | COMPLETED AND TESTED | Read all actual table counts after QA insert and FastAPI restart: MySQL, 7,047 customers, 11 predictions, 2 retention campaigns, 1 assignment, 1 model-metrics row, 3 users, 0 application settings. | The prior report's 8-prediction snapshot differed from a pre-insert read of 10; cause remains unknown. One added QA prediction accounts for the current 11th row. |
| Browser console/network | PARTIALLY VERIFIED | Create, prediction and post-restart profile reload had no application errors or failed API requests; invalid-token handling redirected to sign-in. | Development HMR showed a transient context error and WebSocket `ERR_NETWORK_IO_SUSPENDED`; full reload recovered. Root cause of HMR/socket behavior is undetermined. |

The original CSV hash and size remain unchanged; root `.env` exists and was not displayed. One authorized QA customer and one linked model prediction were added; no pre-existing customer or prediction row was updated or deleted. No credentials were displayed.
