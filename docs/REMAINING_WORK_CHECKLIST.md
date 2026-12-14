# ChurnShield Remaining Work Checklist

**Checked:** 2026-12-10  
**Scope:** Existing project, live local MySQL, current frontend/backend, actual source dataset, model artifacts and targeted end-to-end flows.

## Status key

- **PASS** — exercised and verified with observable results.
- **FAIL** — exercised and not working.
- **NOT TESTED** — not exercised, or the available tool did not establish the result.
- **IN PROGRESS** — actively being worked on.

No unresolved functional failure was reproduced in the checks below. “PASS” is limited to the specific test described; it does not imply exhaustive product QA.

## A. Dataset and MySQL

| Status | Feature | Evidence / remaining work |
|---|---|---|
| PASS | Original CSV identity and preservation | Root file `WA_Fn-UseC_-Telco-Customer-Churn.csv`, 7,043 x 21, 977,501 bytes. Current SHA-256 is `88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a`, matching the previously recorded source hash. |
| PASS | Dataset quality | 0 duplicate rows, 0 duplicate customer IDs; target No 5,174 / Yes 1,869. Eleven whitespace-only `TotalCharges` values occur at tenure 0 and are handled in cleaned data. |
| PASS | Dataset loaded to MySQL | All 7,043 cleaned Telco IDs and checked fields match MySQL; 0 missing IDs and 0 field mismatches. The table has 7,046 rows including three earlier QA customers. |
| PASS | Safe/idempotent import | The additive importer and regression test preserve existing customer IDs; initial import and no-op rerun were verified previously. No dataset import runs on application startup. |
| PASS | MySQL connection and no SQLite fallback | Current SQLAlchemy dialect is `mysql`; scheme is `mysql+pymysql`; database is `churnshield_db`. FastAPI health reports `database_type=mysql`. |
| PASS | Alembic migration/schema | `alembic current` reports `001 (head)` with MySQL migration context. All seven application tables plus `alembic_version` are present. Primary/foreign keys and indexes were verified in the prior live schema check. |
| PASS | Customer and prediction persistence through restart | Before and after restarting FastAPI: 7,046 customers and prediction IDs 1–8 (8 rows) remained. The identified customer `MYSQL-API-VERIFY-20261210` remained with tenure 18 and monthly charges 67.25. Prediction history at `/api/predictions` returned 8 rows after restart. |
| PASS | Existing data preservation | No customer or prediction rows were deleted. Original source CSV and legacy SQLite files remain untouched. |
| NOT TESTED | Docker Compose MySQL startup | Docker was unavailable in the recorded environment; Compose volume and health-check behavior have not been run. |

## B. Machine learning

| Status | Feature | Evidence / remaining work |
|---|---|---|
| PASS | Logistic Regression and Random Forest training/evaluation | Training was run on the actual cleaned Telco data in a temporary workspace; 7,043 rows, stratified 80/20 split, training-only stratified 5-fold CV. |
| PASS | Leakage controls and preprocessing | Saved pipeline has 17 features and excludes `customerID`, `Churn`, `gender`, and `SeniorCitizen`; preprocessing is included in the fitted Joblib pipeline. |
| PASS | Actual model comparison | Logistic Regression: accuracy 0.7353, precision 0.5009, recall 0.7807, F1 0.6102, ROC-AUC 0.8407, CV ROC-AUC 0.8461. Random Forest: 0.7708, 0.5509, 0.7380, 0.6309, 0.8409, CV 0.8446. Logistic Regression is selected by training-only CV ROC-AUC. |
| PASS | Saved-model loading and inference | Artifact `churnshield-20261210T095521Z` contains the complete fitted preprocessing/classifier pipeline and metadata; live individual and batch API predictions used the saved version. |
| PASS | Model metrics in MySQL | The pre-check found no `model_metrics` row. Ran the existing `python -m app.scripts.register_model_metrics` command from the saved model/report; verified one row with the saved model version/name and actual evaluation metrics. Current table count: 1. |
| NOT TESTED | Model performance on a new external holdout | No additional dataset or independent external validation set was available or requested; do not infer generalization from the recorded holdout. |

## C. Individual prediction

| Status | Feature | Evidence / remaining work |
|---|---|---|
| PASS | Protected API and frontend prediction | Previous live API/UI checks generated and displayed probabilities/risk categories using actual customer features and the saved pipeline. |
| PASS | Prediction persistence/history | MySQL held 8 predictions before and after the backend restart; `/api/predictions` returned 8 saved rows. |
| PASS | Historical vs predicted churn distinction | Dashboard historical counts use known `historical_churn` labels; high-risk count/recommendations use latest saved predictions. |
| NOT TESTED | Exhaustive individual-input boundary validation | A full matrix of invalid values across every form field was not exercised. |

## D. Batch prediction

| Status | Feature | Evidence / remaining work |
|---|---|---|
| PASS | Valid CSV without `Churn` | A real two-row feature CSV without a target column was previously uploaded through the API and UI; both rows produced predictions. |
| PASS | Invalid CSV column validation | A CSV missing required model features returned HTTP 422 with the missing column names; MySQL prediction count did not change. |
| PASS | Batch result persistence and export API | Prediction rows are in MySQL; CSV/XLSX prediction exports each contained all 8 current prediction rows. |
| NOT TESTED | Maximum byte/row limit edge cases | The 5 MB and 10,000-row rejection boundaries were not exercised in this continuation. |
| NOT TESTED | Browser download completion | Clicking the CSV export button triggered an HTTP 200 CSV API response, but the browser harness did not emit a download event. API export content was independently parsed and verified. |

## E. Dashboard and analytics

| Status | Feature | Evidence / remaining work |
|---|---|---|
| PASS | Summary metrics and historical churn rate | Prior direct-SQL comparison matched all six summary values. Current labeled population is 7,044: 1,869 historical churned, 5,175 retained, 26.53% historical churn. |
| PASS | Contract and payment analytics | Recomputed groups directly from MySQL using the endpoint’s historical-label filter; values and rounded rates matched both APIs exactly. |
| PASS | Revenue at risk | Independently recomputed latest-prediction probability-weighted monthly charges in SQL; matched API value 123.8413286 and high-risk count 2. |
| PASS | Analytics page data/render smoke test | Browser route rendered actual historical segment charts; route sweep had zero browser console errors, page errors, failed requests, or HTTP error responses. |
| PASS | Predicted vs historical metrics | High-risk customer rows and recommendation text were visible in Retention after asynchronous data loading; they were not counted as historical churn. |

## F. Customer management

| Status | Feature | Evidence / remaining work |
|---|---|---|
| PASS | Create/edit persistence | Live frontend/API customer creation and editing were verified previously; customer remained after refresh, FastAPI restart, and logout/login. |
| PASS | Search, filters and pagination | Browser search after restart returned the identified customer; earlier browser checks exercised contract/historical filters and pagination. |
| PASS | Sorting | Protected customer API request with `sort=tenure&direction=desc` returned a descending tenure page. |
| PASS | Customer detail page | Opened the saved `MYSQL-API-VERIFY-20261210` profile in the browser; its persisted customer fields rendered. |
| PASS | Delete API behavior | Isolated backend tests cover customer deletion. No live customer was deleted, in accordance with the preservation requirement. |
| NOT TESTED | Browser delete confirmation/deletion | The confirmation dialog and live delete path were intentionally not triggered; existing customer data must remain preserved. |

## G. Retention and campaigns

| Status | Feature | Evidence / remaining work |
|---|---|---|
| PASS | High-risk list and recommendations | Live API and browser showed two latest high-risk predictions with actual saved probabilities and rule-based recommendations. |
| PASS | Campaign creation from browser | Created the clearly labeled QA campaign `QA UI Campaign Verification 20261210`; API returned 201 and the campaign rendered in the list. It remains as a test record. |
| PASS | Assignment view/persistence | Browser displayed the existing E2E campaign assignment and its saved status/notes; MySQL contains one assignment. |
| PASS | Campaign API create/assign/status and exports | Live API workflow and export checks passed previously; current campaign table has two records, including the new QA UI test. |
| NOT TESTED | Every assignment/status/outcome control through the browser | Existing assignment display was checked; every mutation control and all outcome states were not exhaustively exercised through the UI. |

## H. Reports

| Status | Feature | Evidence / remaining work |
|---|---|---|
| PASS | Customer CSV and XLSX API exports | Parsed both formats; each contained 7,046 data rows, matching MySQL. |
| PASS | Prediction CSV and XLSX API exports | Parsed both formats; each contained 8 data rows, matching MySQL. |
| PASS | Campaign CSV and XLSX API exports | Parsed both formats; each contained 2 data rows, matching MySQL. |
| PASS | Browser export action reaches backend | Customer CSV button produced HTTP 200 with `text/csv`; no browser console error or UI error banner. |
| NOT TESTED | Browser download receipt/opening | The integrated browser did not emit the expected download event; actual file receipt through a regular desktop browser remains unconfirmed. |

## I. Authentication and security

| Status | Feature | Evidence / remaining work |
|---|---|---|
| PASS | Login/JWT/protected APIs | Live login succeeded; protected routes were exercised. An unauthenticated protected-route check was previously denied. |
| PASS | Registration API | A unique user was registered through the live MySQL API in the earlier integration run; registration returned 201. |
| PASS | Password hashing | Stored QA user value is a bcrypt hash; password verification helper returned true without printing the hash. |
| PASS | Runtime secrets and DB configuration | Root `.env` exists and is ignored; config reports MySQL scheme and configured JWT secret without exposing values. |
| NOT TESTED | Registration form against live MySQL | The live registration API was exercised; the browser registration form was not submitted against the current MySQL-backed session. |
| NOT TESTED | Administrator-only threshold update | Current MySQL has two analyst users and no administrator. No role escalation or security bypass was attempted. |
| NOT TESTED | Full hostile-file/security test matrix | Safe CSV validation and the missing-column rejection were checked; exhaustive upload/security fuzzing was not performed. |

## J. Frontend and application UX

| Status | Feature | Evidence / remaining work |
|---|---|---|
| PASS | Main route loading | Dashboard, Customers, Analytics, Predictions, Retention, Campaigns, Reports and Settings each returned HTTP 200 and mounted the application page. |
| PASS | Browser runtime/network smoke test | Route sweep recorded 0 console errors, 0 page errors, 0 failed requests and 0 HTTP responses >=400. |
| PASS | Responsive smoke check | Earlier check found no horizontal overflow on the Settings page at 390 px width. |
| PASS | Production build/code splitting | Latest `npm run build`: success; 2,079 modules transformed; largest chunk 391.40 kB; no >500 kB warning. |
| NOT TESTED | Exhaustive visible-button/form testing | Main customer, prediction, campaign, report and navigation flows were covered, but every control and invalid/empty/error/loading state was not exhaustively tested. |
| NOT TESTED | Responsive layouts across all pages/devices | Only the earlier 390 px Settings smoke check was run. |
| NOT TESTED | Regular-browser download delivery | API responses passed, but the integrated browser did not report file receipt. |

## Regression results and remaining blockers

- Backend: `python -m pytest tests\test_api.py -q` — **6 passed**.
- Frontend: `npm run build` — **passed**, no large-chunk warning.
- Alembic: `001 (head)` on MySQL.
- Current live DB counts: **7,046 customers, 8 predictions, 2 campaigns, 1 customer-campaign assignment, 1 model-metric record**.
- Root CSV hash remains unchanged.
- Known implementation fixes from prior work remain verified: strict MySQL runtime, lazy route loading, nullable total-charge edit preservation, corrected prediction risk rendering, and `python-jose` 3.5.0 auth tests without deprecation warnings.
- Remaining external/coverage blockers: Docker Compose cannot be run without Docker; admin-only updates cannot be tested without an authorized admin account; exhaustive UX and browser file-receipt checks remain open.
- Current dev services are running at `http://127.0.0.1:5173` and `http://127.0.0.1:8000`.

## UI/UX redesign continuation — 2026-12-10

| Status | Feature | Evidence / remaining work |
|---|---|---|
| PASS | Production build after redesign | `npm run build` succeeded; 2,080 modules, largest chunk 391.40 kB, no large-chunk warning. |
| PASS | Backend regression tests | `python -m pytest tests\test_api.py -q`: 6 passed in 13.64 seconds. |
| PASS | FastAPI restart/MySQL dialect | Restarted port 8000 service; `/api/health` reported healthy/connected and `database_type=mysql`. |
| PASS | Alembic current | MySQL migration context; revision `001 (head)`. |
| PASS | Current database counts | Direct MySQL snapshot after the authorized QA workflow and backend restart: 7,047 customers, 11 predictions, 2 retention campaigns, 1 assignment, 1 model-metrics row, 3 users and 0 application settings. |
| PASS | Customer predicted-risk filtering | Live UI request returned HTTP 200 and exactly 2 saved High-risk customers; both included latest saved prediction data. |
| PASS | Main navigation smoke test | Clicked Dashboard, Customers, Churn Analytics, AI Predictions, Retention Center, Campaigns, Reports and Settings; expected headings rendered; 0 browser errors and 0 failed requests captured. |
| PASS | Mobile/desktop navigation smoke test | At a 390 px browser setting, mobile drawer opened and measured page width was 375/375 with no horizontal overflow; desktop sidebar collapse/expand worked. |
| PASS | Add-customer form and MySQL persistence | User authorized a marked QA row. Frontend POST returned 201; direct MySQL query verified the record; it remained visible after browser refresh and FastAPI restart. It has `historical_churn=NULL`. |
| PASS | New customer profile and saved-model prediction | Opened the QA profile and submitted Predict churn. HTTP 200 returned probability 0.522367, Medium, model `churnshield-20261210T095521Z`; linked prediction and Unknown historical outcome remained after backend restart. |
| PASS | Expired-token handling | Invalid test token caused `/api/auth/me` 401; interceptor removed it and the protected route redirected to `/login`; a full reload had no page errors. |
| PASS | QA data labeling/preservation | Created and retained `CHURNSHIELD-QA-REDESIGN-20261210-01` as explicitly synthetic QA data. No existing customer or prediction row was updated or deleted. |
| NOT TESTED | Administrator-only threshold update | Current MySQL role query showed 3 analyst accounts and no administrator; no privileged write was attempted. |
| NOT TESTED | All responsive pages and every visible control | Only the described navigation/customer-form smoke paths were exercised in this continuation. |
| NOT TESTED | Prediction-count discrepancy provenance | A pre-insert read found 10 versus the preceding report's 8. The authorized QA prediction explains the current 11th row; the earlier 8-to-10 difference remains unexplained. |
| NOT TESTED | Vite HMR WebSocket error provenance | A transient context error and `ERR_NETWORK_IO_SUSPENDED` appeared during live module updates; a full reload recovered. Production build passes, but the development HMR/socket cause was not established. |

One authorized QA customer and its linked prediction were added and retained. No existing customer/prediction rows were deleted or overwritten. The prior 8-prediction snapshot should not be presented as current; use the direct current snapshot above.
