# Master Test Plan (`TEST_PLAN.md`)
## FinLedger360 — Digital Banking, Ledger Reconciliation & Fraud ETL Validator

| Field | Specification |
|---|---|
| **Release Scope** | FinLedger360 v1.0 (ParaBank UI/API + SQLite Settlement Ledger + JMeter Stress + Jenkins CI) |
| **Test Strategy** | Risk-based Shift-Left: UI (Selenium BDD + Playwright JS), API (REST Assured), DB (PyTest), Perf (JMeter), Data Quality (Python + SQL) |
| **Entry Criteria** | Design specs (`PRD.md`, `TRD.md`, `DATABASE_SCHEMA.md`, `UI_UX.md`) approved; JDK 24, Maven 3.9, Node 22, Python 3.13, JMeter 5.6.3 verified |
| **Exit Criteria** | 100% P0 tests pass; 0 ledger imbalances, 0 duplicates, 0 orphan transactions; JMeter HTML dashboard generated; 0 Sev-1 open defects |

---

## Test Scenario Matrix (18 Scenarios — P0 / P1 / P2)

| Test ID | Module / Layer | Priority | Scenario Description | Expected Result & Invariant |
|---|---|---|---|---|
| **TP-01 (TC-01a)** | `ui-selenium-bdd` | **P0** | Login and open a new Savings account from an existing Checking account | Confirmation message + new numeric Account ID generated & clickable |
| **TP-02 (TC-01b)** | `ui-selenium-bdd` | **P0** | Fund transfer via Cucumber `Scenario Outline` (`₹100.00`, `₹250.50`) | Transfer Complete message + source debited and target credited accurately |
| **TP-03** | `ui-selenium-bdd` | **P1** | TestNG `@DataProvider` multi-amount transfer verification (`@regression`) | Each parameterized transfer completes with zero `Thread.sleep()` |
| **TP-04 (TC-02a)** | `ui-playwright-js` | **P0** | Bill Pay positive end-to-end payment flow via POM | `Bill Payment Complete` displayed with payee name & exact amount |
| **TP-05 (TC-02b)** | `ui-playwright-js` | **P0** | Bill Pay negative mismatched/invalid account & empty amount validation | Form validation error displayed; trace/screenshot captured on failure |
| **TP-06 (TC-02c)** | `ui-playwright-js` | **P1** | Hybrid `{ request }` API account lookup + UI balance verification | API balance matches Accounts Overview UI table cell |
| **TP-07 (TC-03a)** | `api-restassured` | **P0** | `GET /customers/{id}/accounts` JSON Schema & JsonPath validation | HTTP `200`, schema valid, `accountId` array non-empty |
| **TP-08 (TC-03b)** | `api-restassured` | **P0** | CRUD chaining: `POST /createAccount` -> `GET /accounts/{id}` -> `POST /transfer` | New account created, transfer succeeds (`200`), balances reflect delta |
| **TP-09 (TC-03c)** | `api-restassured` | **P0** | Negative API tests: invalid customer (`400`/`404`), invalid account (`400`/`404`), unauthorized (`401`/`403`) | Appropriate error HTTP status returned without server crash |
| **TP-10 (TC-04a)** | `py-pytest-suite` | **P1** | PyTest `ledger_db` fixture verifying transfer persistence (`@pytest.mark.smoke`) | Matching row in `fact_ledger` with `POSTED` status & positive `txn_amount` |
| **TP-11 (TC-04b)** | `py-pytest-suite` | **P1** | PyTest parameterized ACID balance conservation check | `ABS(opening + credit - debit - closing) <= 0.0001` for all accounts |
| **TP-12 (TC-04c)** | `py-pytest-suite` | **P2** | PyTest negative constraint test: duplicate `txn_ref_id` & orphan `account_id` rejected | SQLite `UNIQUE` / `FOREIGN KEY` constraints raise `IntegrityError` |
| **TP-13 (TC-05a)** | `perf-jmeter` | **P0** | 15-user Load Thread Group on `/accounts/{id}` and `/transfer` with `${accountId}` correlation | Non-GUI `.jtl` + HTML dashboard; `p95 < 1500 ms` on healthy target |
| **TP-14 (TC-05b)** | `perf-jmeter` | **P0** | 40-user Stress step-up Thread Group to detect DB lock & connection pool saturation | Latency spike / error rate documented in bottleneck root-cause summary |
| **TP-15 (TC-06a)** | `etl-ledger-checks` | **P0** | Settlement ETL (`staging_txns -> fact_ledger`) ACID balance reconciliation | `LEDGER_IMBALANCE` query returns `0` rows |
| **TP-16 (TC-06b)** | `etl-ledger-checks` | **P0** | Settlement ETL duplicate `txn_ref_id` & orphan `account_id` guard | `DUPLICATE_TXN` and `ORPHAN_ACCOUNT` queries return `0` rows |
| **TP-17 (TC-06c)** | `etl-ledger-checks` | **P1** | Settlement ETL null/negative amount rejection & quarantine | Malformed staging rows quarantined in `etl_audit_log`; `0` invalid rows in `fact_ledger` |
| **TP-18 (TC-07)** | `etl-ledger-checks` | **P1** | High-value spike (`> ₹1,00,000`) and `3-sigma` outlier detection | `is_high_value_outlier = 1` flagged for spikes and logged for fraud review |
