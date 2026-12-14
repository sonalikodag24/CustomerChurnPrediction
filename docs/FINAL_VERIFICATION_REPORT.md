# ChurnShield Final Verification Report

**Verification date:** 2026-12-10  
**Scope:** Live MySQL database, original dataset, saved/trained model, backend API tests, production build, and browser workflows. Credentials were not displayed.

## Verification summary

| Feature | Implementation status | Test performed | Test result | Remaining issue |
|---|---|---|---|---|
| Original CSV integrity | COMPLETED AND TESTED | Inspected root CSV metadata and SHA-256 before/after import and training verification | 7,043 rows x 21 columns; source hash remains `88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a` | None observed |
| Dataset quality | COMPLETED AND TESTED | Checked source and cleaned shape, missing values, duplicates, IDs, target counts, types, categorical domains and numeric ranges | Source 7,043 x 21; 0 duplicate rows/IDs; 11 whitespace `TotalCharges` values (all tenure 0); cleaned data has 0 nulls/duplicates/invalid categorical values and valid numeric domains | Raw source `TotalCharges` is text; cleaned data converts it to numeric and maps tenure-zero blanks to 0 |
| Telco dataset in MySQL | COMPLETED AND TESTED | Compared cleaned CSV IDs and fields with rows in MySQL | All 7,043 expected IDs present; 0 missing IDs; 0 field mismatches; target counts match | Total table is 7,046 because it also contains 3 clearly identified QA customers |
| Safe dataset importer | COMPLETED AND TESTED | Added only absent customer IDs; regression test verified existing row preservation and rerun safety; reran importer against live MySQL | Initial import: 7,043 imported, 0 overlaps; repeat: 0 imported, 7,043 skipped; existing QA rows preserved | Import is explicit and is not run automatically at startup |
| Model training and selection | COMPLETED AND TESTED | Ran the training script on a temporary copy of the actual cleaned data and original CSV | 7,043 rows trained; Logistic Regression selected with training-only stratified 5-fold CV ROC-AUC 0.8461 vs. 0.8446 for Random Forest | Verification used a temporary workspace so deployed model/report files were not overwritten |
| Logistic Regression evaluation | COMPLETED AND TESTED | Evaluated on the stratified holdout set | Accuracy 0.7353; precision 0.5009; recall 0.7807; F1 0.6102; ROC-AUC 0.8407 | None for the recorded evaluation |
| Random Forest evaluation | COMPLETED AND TESTED | Evaluated on the same stratified holdout set | Accuracy 0.7708; precision 0.5509; recall 0.7380; F1 0.6309; ROC-AUC 0.8409 | Selection was not based on holdout metrics; Logistic Regression had higher training-only CV ROC-AUC |
| Feature leakage controls | COMPLETED AND TESTED | Inspected training feature construction and saved pipeline metadata | `customerID` and `Churn` are excluded; pipeline uses 17 features | `gender` and `SeniorCitizen` are also excluded as documented |
| Saved model loading | COMPLETED AND TESTED | Loaded the existing versioned fitted pipeline with Joblib and made an API prediction | `churnshield-20261210T095521Z`; preprocessing and classifier pipeline loaded successfully with 17 features | Training verification artifact was temporary; deployed artifact remained unchanged |
| Project `.env` file | COMPLETED AND TESTED | Checked the project root and loaded configuration through SQLAlchemy | `.env` exists; database dialect is `mysql+pymysql`; runtime is `development`; JWT secret is configured | Secrets were not printed |
| MySQL server and database | COMPLETED AND TESTED | Executed `SELECT 1, DATABASE(), VERSION()` through the SQLAlchemy engine | Connected to `churnshield_db`; MySQL server major version 8 | None |
| MySQL connection and authentication | COMPLETED AND TESTED | Started SQLAlchemy/PyMySQL and queried `DATABASE()` and `VERSION()` | Authenticated connection passed | Credentials remain only in the ignored `.env` |
| Alembic migration | COMPLETED AND TESTED | Ran `python -m alembic -c ..\alembic.ini upgrade head` and `current` | Revision `001 (head)` applied by MySQL; migration context confirmed `MySQLImpl` | None |
| MySQL schema | COMPLETED AND TESTED | Inspected MySQL table names, primary keys, foreign keys and indexes | All seven application tables plus `alembic_version` exist; keys and indexes verified | None |
| FastAPI MySQL startup | COMPLETED AND TESTED | Started Uvicorn and called `/api/health` before and after restart | `{"status":"healthy","database":"connected","database_type":"mysql"}` | Not SQLite |
| Live customer/prediction totals | COMPLETED AND TESTED | Queried MySQL after API/UI tests | 7,046 customers; 8 saved predictions at final check | Includes test records intentionally retained |
| Dashboard database parity | COMPLETED AND TESTED | Compared summary endpoint values to direct SQL counts, average, revenue and latest-prediction queries | All six comparisons matched; historical churn 1,869, retained 5,175, historical churn rate 26.53%, latest high-risk predicted customers 2 | Historical label rate and predicted-risk count are separate metrics |
| Customer search/filter/pagination | COMPLETED AND TESTED | Tested MySQL API query parameters and browser search, contract/historical-label controls, and next-page navigation | Search found the unique test customer; browser filter showed 1,308 records with all 20 visible rows matching One year/No; pagination advanced from page 1 to 2 of 353 | None observed in tested flows |
| Individual prediction API | COMPLETED AND TESTED | Predicted from an actual Telco record via protected API | HTTP 200; probability 0.8152758; High risk; prediction persisted in MySQL | This is historical-pattern classification, not a forecast horizon |
| Batch prediction API | COMPLETED AND TESTED | Uploaded 2-row CSV containing model features but no `Churn` column | HTTP 200; processed 2; 0 row errors; both prediction rows persisted | None observed |
| Individual prediction UI | COMPLETED AND TESTED | Submitted the Predictions form against live FastAPI/MySQL | Result displayed (54.7%, Medium risk); prediction history updated | A UI runtime error discovered during this check was fixed and reverified |
| Batch prediction UI | COMPLETED AND TESTED | Uploaded a temporary 2-row real-data CSV without `Churn` through the browser | UI displayed 2 predictions created; no console errors or failed requests | Temporary upload file was only a test fixture |
| Retention recommendations | COMPLETED AND TESTED | Created a labeled QA profile, predicted it, then queried recommendations/high-risk routes | Actual predicted risk High (0.904594); recommendation present for that customer; endpoints returned 200 | Recommendation is rule-based and depends on saved prediction and customer profile |
| Campaign management | COMPLETED AND TESTED | Created campaign, assigned QA customer, updated status, and read assignments/list | Create 201, assignment 201, update 200; assignment read back correctly | QA campaign retained |
| CSV and Excel report exports | COMPLETED AND TESTED | Requested customer, prediction and campaign exports in CSV and XLSX | All six exports returned 200 with non-empty files and expected content types | Exports include QA records currently in the database |
| Registration/login/protected APIs | COMPLETED AND TESTED | Registered unique MySQL E2E user, logged in, fetched `/me`, tested customers without token | Registration 201, login 200, `/me` 200, protected route 403 without token | E2E account retained |
| Browser route/API integration | COMPLETED AND TESTED | Visited dashboard, customers, analytics, predictions, retention, campaigns, reports and settings on live backend | All pages loaded; Settings reported MySQL connected; final prediction/batch actions had 0 console errors and 0 failed requests | None observed in tested flows |
| Prediction UI bug | COMPLETED AND TESTED | Browser submission exposed `risk_category.toLower()` runtime TypeError; changed to `toLowerCase()` and reran UI flows/build | Individual and batch prediction render successfully; no console errors | None observed after fix |
| MySQL customer creation | COMPLETED AND TESTED | Added `MYSQL-PERSIST-001` through the React frontend | Customer appeared in MySQL with monthly charges 68.75 initially | Test record intentionally retained for verification |
| API MySQL customer creation | COMPLETED AND TESTED | Posted a protected `/api/customers` request for `MYSQL-API-VERIFY-20261210` | HTTP 201 returned; customer created in `churnshield_db` | Clearly identified test record retained; no existing records deleted |
| API customer MySQL verification | COMPLETED AND TESTED | Queried `churnshield_db.customers` directly after the API request | `MYSQL-API-VERIFY-20261210` found with tenure 18 and monthly charges 67.25 | None |
| Frontend refresh after API insert | COMPLETED AND TESTED | Refreshed `/customers` in the active browser page | Customer remained visible with monthly charges 67.25 and total charges 1210.50 | None |
| Backend restart customer persistence | COMPLETED AND TESTED | Stopped and restarted Uvicorn, called health, and queried MySQL and the frontend | Health remained MySQL; customer remained in MySQL and on the refreshed frontend | No SQLite fallback observed |
| Browser refresh persistence | COMPLETED AND TESTED | Re-loaded the Customers page after browser creation | Customer remained visible | None |
| MySQL customer update | COMPLETED AND TESTED | Edited monthly charges in the browser, then queried MySQL | Updated monthly charges 73.25; unknown total charges remained `NULL` instead of 0 | Frontend null conversion was fixed |
| Backend restart persistence | COMPLETED AND TESTED | Stopped and restarted Uvicorn, queried MySQL and rechecked the frontend API | Customer remained in MySQL with monthly charges 73.25 | None |
| Logout/login persistence | COMPLETED AND TESTED | Logged out and logged in as the QA account, then reopened Customers | Customer remained accessible after re-authentication | Test account is in MySQL |
| Backend API suite | COMPLETED AND TESTED | Ran `python -m pytest tests/test_api.py -q` from `backend/` against isolated test SQLite after adding safe importer regression test | 6 passed; 0 warnings | Test suite SQLite is isolated; live MySQL integration is separately verified above |
| JWT datetime deprecation | COMPLETED AND TESTED | Identified `datetime.utcnow()` in installed `python-jose==3.3.0` JWT validation, upgraded to `3.5.0`, and reran auth/API tests | 3.5.0 package source contains no `datetime.utcnow` or `utcnow`; 5 auth/API tests pass with 0 warnings | Pin is recorded in `backend/requirements.txt` |
| Browser registration and login | COMPLETED AND TESTED | Prior browser registration plus live MySQL API registration/login; browser authenticated as MySQL QA user | Registration/login and protected dashboard/page access succeeded | UI form registration was previously run against isolated test DB; current live registration was API-tested |
| Browser navigation | COMPLETED AND TESTED | Opened Dashboard, Customers, Analytics, Predictions, Retention, Campaigns, Reports and Settings against live backend | All routes rendered; Settings displayed `MySQL connected` | Limited smoke test, not exhaustive interaction testing of every control |
| Browser customer CRUD | COMPLETED AND TESTED | Created/updated customer through live frontend, refresh, backend restart, logout/login | Customer remained visible and update persisted in MySQL; null total charges remained NULL after bug fix | Test customer intentionally retained |
| Local development CORS | COMPLETED AND TESTED | Sent an OPTIONS preflight from `http://127.0.0.1:5173` | Response allowed the origin; defaults now include both localhost variants | None observed for these two local origins |
| Responsive layout smoke test | COMPLETED AND TESTED | Checked Settings at a 390 px viewport | No horizontal document overflow observed | This is a limited viewport smoke test, not exhaustive responsive testing |
| Frontend route code splitting | COMPLETED AND TESTED | Added React lazy loading and Suspense around route components, then ran the production build | Build succeeded; no chunk exceeded the 500 kB warning threshold | Largest route/shared chunks are 391.40 kB and 259.27 kB |
| Frontend production build | COMPLETED AND TESTED | Ran `npm run build` in `frontend/` | Vite build succeeded; 2,079 modules transformed; no large-bundle warning | Route chunks and shared Recharts chunk should remain under review as features grow |
| Database status display | COMPLETED AND TESTED | Inspected Settings while connected to live MySQL | UI displayed `MySQL connected` | None observed |
| Docker MySQL service | IMPLEMENTED BUT NOT TESTED | Inspected Compose configuration; Docker CLI unavailable | Named persistent volume and MySQL health check are configured in source | Docker/Compose service startup was not run |

## Dataset inspection

| Property | Observed value |
|---|---|
| Filename | `WA_Fn-UseC_-Telco-Customer-Churn.csv` (project root) |
| Shape | 7,043 rows x 21 columns |
| File size | 977,501 bytes |
| Duplicate complete records | 0 |
| Duplicate customer IDs | 0 |
| Target counts | No: 5,174; Yes: 1,869 |
| Historical churn rate | 26.54% |
| Missing values | Pandas NA count is 0; 11 whitespace-only `TotalCharges` entries are nonnumeric |
| Whitespace charge rows | All 11 have tenure 0 |
| Numeric ranges observed | tenure 0–72; monthly charges 18.25–118.75; valid total charges 18.8–8,684.8 |
| Cleaned numeric ranges | tenure 0–72; monthly charges 18.25–118.75; total charges 0–8,684.8 |
| Cleaned data types | `SeniorCitizen` int64; `tenure` int64; `MonthlyCharges` float64; `TotalCharges` float64; `Churn` object |
| Categorical domain violations | 0 |
| Original checksum | SHA-256 `88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a` |

The original CSV was not modified. Existing SQLite database files were preserved.

The cleaned dataset was imported additively into MySQL after confirming zero overlap with the customer IDs already present. Direct comparison against MySQL found all 7,043 dataset IDs, matching `Churn`, tenure and charge values, with zero field mismatches. The table contains 7,046 customers total because three separate QA customers were preserved.

## Model evaluation

The pipeline uses preprocessing and excludes `customerID`, `Churn`, `gender`, and `SeniorCitizen` from inputs. A stratified split is used for holdout evaluation. Model selection uses only stratified cross-validation on the training partition, avoiding selection on holdout metrics.

| Model | Training CV ROC-AUC mean | Holdout accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|
| Logistic Regression (selected) | 0.8461 | 0.7353 | 0.5009 | 0.7807 | 0.6102 | 0.8407 |
| Random Forest | 0.8446 | 0.7708 | 0.5509 | 0.7380 | 0.6309 | 0.8409 |

The versioned model artifact is `churnshield-20261210T095521Z`. Metrics are actual run outputs, not fabricated.

The training script was also executed successfully on a temporary copy of the actual original and cleaned datasets. It reproduced the metrics above, saved a fitted pipeline in that temporary workspace, and did not overwrite the project's deployed model artifact or evaluation report.

## Historical churn vs. model predictions

- `historical_churn` and dashboard churn rate come from the dataset/customer records' known `Churn` labels.
- Live imported dataset labels: 1,869 `Yes`, 5,174 `No`; the additional QA rows alter the total customer counts and add one known `No` and two unknown labels.
- Current dashboard: 7,046 customers; 1,869 historically churned; 5,175 historically retained; historical churn rate 26.53% over the 7,044 labeled rows.
- `high_risk_customers` is a separate count of two customers based on their latest saved model prediction. It is not a historical churn count.
- A model probability/risk category is a historical-pattern classification, not a validated future-duration forecast.

## MySQL status and prerequisite

A project-root `.env` now exists and loaded successfully. SQLAlchemy used `mysql+pymysql`, connected to `churnshield_db`, and no credentials were printed.

Verified environment:

- `.env` exists at the project root.
- Runtime environment: `development`.
- Database dialect: `mysql+pymysql`.
- JWT secret: configured.
- Database host: `127.0.0.1:3306`.
- Database name: `churnshield_db`.
- Alembic revision: `001 (head)`.

Docker and the MySQL command-line client remain unavailable on PATH, but they were not required because SQLAlchemy and Alembic authenticated directly through PyMySQL.

## Remaining work

1. Keep the configured `.env` local and never commit or share it.
2. The tested live workflows all passed; administrator-only risk-threshold writes were not tested because no admin test account was available.
3. Docker Compose startup was not tested because Docker is unavailable.
4. QA users, customers, predictions and campaign records created during live verification are retained; no existing records were deleted.
5. Continue using the test suite as regression coverage for the importer and prediction UI fix.

## Continuation verification — 2026-12-10

This section records checks performed after the report above. It supersedes any stale environment statement elsewhere in the project documentation.

| Feature | Implementation status | Test performed | Test result | Remaining issue |
|---|---|---|---|---|
| Live backend after restart | COMPLETED AND TESTED | Restarted FastAPI, requested `/api/health`, queried MySQL before/after | Health reported MySQL; 7,046 customers and prediction IDs 1–8 persisted. The identified API customer remained with tenure 18 and monthly charges 67.25. | No data was deleted. |
| Prediction history after restart | COMPLETED AND TESTED | Requested the implemented `/api/predictions` route after restart | HTTP 200; total 8 saved predictions. | The API route is `/api/predictions`, not `/api/predictions/history`. |
| Model metrics database record | COMPLETED AND TESTED | Found the table empty, ran the existing `python -m app.scripts.register_model_metrics` command, then queried MySQL | One row now exists for `churnshield-20261210T095521Z` / `logistic_regression`; stored values match the saved evaluation report (accuracy 0.735273, precision 0.500858, recall 0.780749, F1 0.610240, ROC-AUC 0.840714). | Registration remains an explicit command after training. |
| Contract/payment dashboard parity | COMPLETED AND TESTED | Compared both authenticated API groupings against equivalent MySQL grouped queries, normalizing SQL Decimal values to numbers | Contract and payment group counts, churn counts and displayed rates matched exactly. | None observed. |
| Revenue-at-risk parity | COMPLETED AND TESTED | Independently computed latest-prediction probability-weighted monthly charges from MySQL | API and SQL both returned 2 high-risk records and 123.8413286 weighted monthly revenue. | This is probability-weighted monthly charges, not realized or forecast revenue. |
| Batch missing-column validation | COMPLETED AND TESTED | Uploaded a CSV with no required prediction features | HTTP 422 with missing-feature details; prediction row count did not change. | 5 MB/10,000-row limit boundaries were not separately exercised. |
| Customer sorting and profile UI | COMPLETED AND TESTED | Queried API with `sort=tenure&direction=desc`; opened the persisted test customer profile after backend restart | Tenure values were descending; profile rendered persisted customer fields. | No live delete was performed to preserve data. |
| Main browser route integration | COMPLETED AND TESTED | Visited all eight main routes on the running app while collecting page errors, console errors, failed requests and HTTP error responses | All routes returned 200 and mounted the app; 0 console errors, 0 page errors, 0 failed requests, 0 responses >=400. | This is a route smoke test, not exhaustive control/state coverage. |
| Retention UI | COMPLETED AND TESTED | Opened Retention and waited for asynchronous API results | Two actual latest high-risk predictions and their recommendations rendered. | Recommendation rules are not causal or a forecast horizon. |
| Campaign browser create/list | COMPLETED AND TESTED | Created `QA UI Campaign Verification 20261210` and waited for the API response/list entry | POST returned 201; campaign rendered. Current MySQL campaign count is 2; 1 customer assignment remains. | The clearly labeled QA campaign is retained. All assignment outcome controls were not exhaustively tested through UI. |
| Customer, prediction and campaign exports | COMPLETED AND TESTED | Parsed each CSV and XLSX response and compared data rows to current MySQL table counts | All six formats matched: customers 7,046 rows, predictions 8, campaigns 2. | Browser CSV click returned HTTP 200, but the integrated browser did not emit a download event; desktop-browser file receipt remains unverified. |
| Password storage | COMPLETED AND TESTED | Checked stored QA password format and ran the repository hash verifier | Stored value is bcrypt and verification succeeded; hash/password were not printed. | No admin account is available. |
| Final backend tests | COMPLETED AND TESTED | Ran `python -m pytest tests\test_api.py -q` | 6 passed in 11.23 seconds. | Live MySQL checks are separate from isolated SQLite tests. |
| Final frontend production build | COMPLETED AND TESTED | Ran `npm run build` | Vite succeeded; 2,079 modules transformed; largest chunk 391.40 kB; no large-chunk warning. | Continue monitoring bundle growth. |
| Final migration status | COMPLETED AND TESTED | Ran `python -m alembic -c ..\alembic.ini current` from `backend/` | MySQL implementation; revision `001 (head)`. | None. |
| Original CSV preservation | COMPLETED AND TESTED | Recomputed root CSV SHA-256 and size | SHA-256 unchanged; 977,501 bytes. | None. |
| Docker Compose startup | NOT TESTED | Docker is not installed/available in this environment | No Compose startup result is claimed. | Install Docker Desktop to test the optional Compose service. |
| Administrator-only threshold write | NOT TESTED | Inspected current database roles | Two users are analysts; no administrator account was available. | Use an authorized admin account; do not bypass role checks. |
| Exhaustive UX and browser downloads | NOT TESTED | Route smoke test and representative form/API flows only | Main paths passed; every button, loading/empty/error state, device size, and actual downloaded file was not verified. | Requires broader manual/browser QA. |

### Current live database snapshot

The final checks found **7,046 customers, 8 predictions, 2 campaigns, 1 customer-campaign assignment, and 1 model-metric row**. The second campaign is the explicitly named UI QA campaign above. The original source CSV remains unchanged. Historical churn counts (1,869 Yes / 5,175 No across 7,044 labeled rows) remain distinct from the 2 latest high-risk predictions.

### Current readiness

ChurnShield is suitable for a local portfolio demonstration of the verified flows, with clearly labeled QA records and the limitations above. It is **not certified ready for public deployment**: deployment approval was not given, and production hardening, authorized administrator testing, Docker verification, exhaustive UX/security testing, and independent model validation remain outstanding.

## UI/UX redesign continuation — 2026-12-10

| Feature | Status | Test performed | Result | Remaining issue |
|---|---|---|---|---|
| Redesigned frontend production build | COMPLETED AND TESTED | Ran `npm run build` in `frontend/` after the customer-dialog and expired-session fixes | Vite succeeded; 2,080 modules transformed. The largest chunk was 391.40 kB; route chunks were emitted and no large-chunk warning appeared. | Keep monitoring bundle growth. |
| Backend regression suite | COMPLETED AND TESTED | Ran `python -m pytest tests\test_api.py -q` from `backend/` | 6 passed in 13.64 seconds. | Tests use isolated test SQLite; live MySQL checks are separate. |
| Restarted FastAPI and active database | COMPLETED AND TESTED | Restarted the identified listener on port 8000, then requested `/api/health` | Health returned `healthy`, `connected`, `database_type=mysql`. | None observed. |
| Alembic migration status | COMPLETED AND TESTED | Ran `python -m alembic -c ..\alembic.ini current` from `backend/` | MySQL migration implementation; `001 (head)`. | None observed. |
| Live MySQL snapshot | COMPLETED AND TESTED | Read the database dialect and counts from the configured SQLAlchemy engine; listed actual tables after the QA create/predict/restart flow | `mysql`; 7,047 customers, 11 predictions, 2 retention campaigns, 1 customer-campaign assignment, 1 model-metrics row, 3 users, and 0 application settings. | The earlier report recorded 8 predictions; a later pre-test read in this continuation found 10. The cause of the earlier 8-to-10 difference remains unknown. The additional customer and prediction in the current snapshot are the QA records described below. |
| Live dashboard/customer metrics | COMPLETED AND TESTED (SMOKE TEST) | Inspected Dashboard before QA insertion and Customers immediately after saving it | Dashboard displayed 7,046 before the insert, 1,869 historical churned, 5,175 retained, 26.53% historical churn and `$124` rounded risk-weighted monthly charges. Customer Management refreshed to 7,047 total customers, the same historical counts and 2 high-risk predictions after the insert. | A post-insert Dashboard render was not repeated because the browser JWT expired later; data-source parity was verified in the previous audit. |
| Predicted-risk customer filter | COMPLETED AND TESTED | Selected High in Customer Management and inspected the authenticated API response | HTTP 200; exactly 2 rows returned, each with a latest saved High prediction; UI showed 2 rows. | None observed. |
| Administrator-only threshold update | NOT TESTED | Queried MySQL user-role counts without retrieving emails or credentials | All 3 current users have the analyst role; no administrator account is available. | Requires an authorized administrator account; no role checks were bypassed. |
| Main navigation routes | COMPLETED AND TESTED | Clicked Dashboard, Customers, Churn Analytics, AI Predictions, Retention Center, Campaigns, Reports and Settings | All eight routes rendered their expected headings; 0 browser console/page errors and 0 failed requests were captured. | Smoke test only; it does not cover every control on each route. |
| Responsive navigation | COMPLETED AND TESTED | Opened the mobile navigation at a 390 px browser setting and tested desktop collapse/expand | Mobile drawer opened; measured document widths were 375 px scroll / 375 px client (no horizontal overflow). Desktop collapse and expand buttons worked. | Other page/device combinations were not exhaustively checked. |
| Add-customer dialog | COMPLETED AND TESTED | Opened the redesigned form, checked accessible dialog semantics and required fields, submitted the authorized QA record, then verified the success state | Save returned HTTP 201; the notification appeared; the customer was visible with “Unknown” historical status and “No prediction” before prediction. | The QA-only record is intentionally retained. |
| Customer creation through redesigned form | COMPLETED AND TESTED | Submitted `CHURNSHIELD-QA-REDESIGN-20261210-01` through the React UI, queried MySQL, refreshed the browser, and repeated verification after restarting FastAPI | MySQL stored tenure 18, monthly charges 67.25, `historical_churn=NULL`, and `total_charges=NULL`. Customer count became 7,047; the customer remained searchable after browser refresh and backend restart. | This is explicitly labeled synthetic QA data, not a real customer or dataset record. |
| Customer profile and individual prediction | COMPLETED AND TESTED | Opened the new profile and used Predict churn; inspected the response, MySQL row, profile, and profile again after backend restart | Saved-model endpoint returned HTTP 200: probability `0.522367`, Medium, model `churnshield-20261210T095521Z`. MySQL held the linked prediction; profile reload after restart showed the same prediction and historical outcome remained Unknown. | This prediction is a QA output for synthetic inputs; do not treat it as a dataset evaluation metric. |
| Expired-token handling | COMPLETED AND TESTED | Replaced the expired browser token with an invalid test token and reloaded a protected route | `/api/auth/me` returned 401; the client cleared the token and redirected to `/login`. A subsequent full-page reload showed the sign-in screen with 0 page errors or failed requests. | Actual password login was not repeated because no user password was supplied. |
| Existing data and source CSV | COMPLETED AND TESTED | Queried all MySQL table counts and checked `.env` presence and the original CSV hash | One authorized QA customer and one linked prediction were added; no existing customer/prediction row was updated or deleted. Root CSV remains 977,501 bytes with SHA-256 `88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a`; `.env` exists and its contents were not displayed. | The prior report's 8-to-10 prediction-count difference remains unexplained. |
| Browser console/network | PARTIALLY VERIFIED | Captured console, page errors, failed requests and API error responses during create, prediction, refresh, post-restart reload and invalid-token handling | Create/predict/profile reload had 0 application errors or failed API requests. Invalid-token checks produced expected 401 responses and redirected to sign-in. During development HMR, a transient `useAuth(...)` context error and Vite WebSocket `ERR_NETWORK_IO_SUSPENDED` appeared; a full reload recovered and subsequent checks had 0 page errors. | HMR/socket failure provenance is unknown; production build succeeds. |

### Current continuation results

The customer table showed original IDs and “Unnamed Customer” where the source has no name. Historical outcomes and predicted risk remained separate. The user authorized one clearly labeled QA record; it was created through the redesigned form, predicted using the saved pipeline, and verified in MySQL and the browser after refresh and backend restart. It remains in the database. The new QA data is excluded from historical churn counts because its outcome is `NULL`. An expired JWT initially left the layout showing an API error; the new response interceptor now clears expired/invalid tokens and returns the user to sign-in.

## Frontend and end-to-end continuation — 2026-12-10 19:25 +05:30

The user requested reuse of the existing QA customer and no additional synthetic customer. No new customer or prediction was written in this continuation. The shared browser remained at `/login` on all inspected pages, so protected UI checks could not be repeated without a valid authenticated session. FastAPI was not restarted.

| # | Feature | Status | Test/result and limitation |
|---:|---|---|---|
| 1 | React/Vite frontend running | PASS | `GET http://127.0.0.1:5173/` returned HTTP 200. |
| 2 | Open local ChurnShield | PASS | Shared browser loaded the ChurnShield sign-in page. Protected dashboard pages were not accessible in the observed session. |
| 3 | Sidebar navigation pages | PASS (previous verification) | Eight route headings were previously visited successfully; not repeated because the current shared browser is unauthenticated. |
| 4 | Redesigned Customers page | PASS (previous verification) | Customer list, summary, high-risk filter, mobile drawer and sorting were exercised previously; not repeated in this browser session. |
| 5 | Add Customer form | PASS (previous verification) | The form opened, showed required fields, submitted the authorized QA record and displayed a success notification in the prior continuation. No new form submission was made now. |
| 6 | Save a new test customer through the API | NOT TESTED | The user selected “use existing QA record; do not add another.” No new customer was created. |
| 7 | Verify customer in MySQL | PASS | Read-only SQLAlchemy/ORM check confirmed MySQL dialect, 7,047 customers, and existing `CHURNSHIELD-QA-REDESIGN-20261210-01` with unknown historical churn and one linked prediction. |
| 8 | Browser refresh/persistence | PASS (previous verification) | The QA customer was previously verified after browser refresh and backend restart; it remains in the current MySQL read. |
| 9 | Customer search and filters | PASS (previous verification) | Search and live High-risk filter were previously exercised; the filter returned two rows with saved High predictions. Not repeated without authentication. |
| 10 | Customer details | PASS (previous verification) | The QA profile previously rendered customer, billing, historical status, prediction and history fields after restart. |
| 11 | Individual churn prediction | PASS (previous verification) | Saved-model endpoint returned HTTP 200 with 52.2367% Medium for the QA record; it is synthetic-input output, not a dataset metric. |
| 12 | Batch CSV prediction | PASS (previous verification) | A two-row CSV without `Churn` was previously processed; not repeated because the current browser is unauthenticated. Original CSV was not uploaded or changed. |
| 13 | Prediction-history persistence | PASS | Current MySQL read found 11 prediction rows and one prediction linked to the existing QA customer. |
| 14 | Dashboard uses backend data | PASS (previous verification) | Previous browser/SQL checks matched dashboard aggregates; current MySQL counts were read, but a post-login dashboard refresh was not possible in this continuation. |
| 15 | Retention Center and Campaigns | PASS (previous verification) | High-risk recommendations and saved campaigns/assignment were previously rendered and exercised; not repeated now. |
| 16 | Reports and CSV/Excel exports | PASS (previous API verification) | Customer, prediction and campaign CSV/XLSX APIs were previously parsed and checked. Browser download receipt was not confirmed; export counts were not rechecked after the QA records changed. |
| 17 | Browser console and failed requests | NOT TESTED (authenticated flow) | No authenticated route was available now. Earlier controlled flows had no failed API requests, but Vite HMR WebSocket errors while idle remain an unresolved development-browser issue. |
| 18 | Frontend production build | PASS | Latest `npm run build`: 2,080 modules; maximum chunk 391.40 kB; no large-chunk warning. |
| 19 | Backend test suite | NOT TESTED | `backend/tests/test_api.py` forcibly sets a temporary SQLite URL. The suite was not run because this request explicitly says not to use SQLite. The prior 6-pass result was from that isolated SQLite suite, not a MySQL test. |

### Current blockers

- Protected browser verification requires signing in; all shared pages still showed the login/register forms. Do not send a password in chat.
- The new-customer write step was intentionally not repeated: the user chose the existing QA record only and prohibited invented customer details.
- Backend pytest was not run because its fixture uses SQLite. Live MySQL health/dialect and existing QA records were checked without writes.
- A new batch upload, campaign mutations, report downloads and post-login dashboard check remain untested in this continuation; prior successful checks are documented above.
