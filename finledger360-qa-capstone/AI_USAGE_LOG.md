# Responsible AI Usage, SQL Review & Anomaly Detection Log (`AI_USAGE_LOG.md`)
## FinLedger360 — TC-07 AI-Assisted Boundary Testing, Failure Triage & Human Review

---

## 1. Boundary Test Data Matrix (AI-Assisted Generation + Human Verification)

| Boundary Case | Target Module | Input Value | Expected Behavior | Human Verification Result |
|---|---|---|---|---|
| **Negative Amount** | `etl-ledger-checks` (`TXN-NEG-1`) | `-250.00` | Quarantined by `settlement_etl.py`; `fact_ledger` `CHECK(txn_amount > 0)` blocks insert | **Verified Pass** (quarantined to `etl_audit_log`) |
| **NULL Amount** | `etl-ledger-checks` (`TXN-NULL-1`) | `NULL` | Quarantined prior to `fact_ledger` load | **Verified Pass** (quarantined to `etl_audit_log`) |
| **Minimum Positive Unit** | `py-pytest-suite` / `etl-ledger-checks` | `0.01` | Valid `POSTED` entry; included in `SUM(credit)/SUM(debit)` | **Verified Pass** |
| **Just Below Fraud Threshold** | `etl-ledger-checks` (`TXN-3011`) | `99,999.99` | Valid `POSTED`; `is_high_value_outlier = 0` | **Verified Pass** |
| **Exact Fraud Boundary** | `etl-ledger-checks` (`TXN-3012`) | `1,00,000.00` | Valid `POSTED`; `is_high_value_outlier = 0` (rule is strictly `> 100000`) | **Verified Pass** |
| **High-Value Spike (`> ₹1,00,000`)** | `etl-ledger-checks` (`TXN-3013`) | `2,50,000.00` | Settled as `FLAGGED`; `is_high_value_outlier = 1`, `z_score = 3.0167`, logged in `HIGH_VALUE_SPIKE` | **Verified Pass** |
| **Duplicate `txn_ref_id`** | `etl-ledger-checks` / `py-pytest-suite` | `TXN-3001` (2x) | Quarantined in ETL; `sqlite3.IntegrityError` raised on direct insert | **Verified Pass** |
| **Orphan `account_id`** | `etl-ledger-checks` / `py-pytest-suite` | `ACC-9999` | Quarantined in ETL; `FOREIGN KEY` constraint blocks orphan insert | **Verified Pass** |

---

## 2. AI SQL Review & Self-Healing Locator Audit

### 2.1 SQL Invariant Review
- **Prompt / Review Focus**: Audited `ledger_reconciliation.sql` for floating-point rounding drift and `NULL` aggregation hazards when an account in `dim_accounts` has zero transactions in `fact_ledger`.
- **Human Review Findings & Fixes Applied**:
  1. Wrapped `SUM(CASE ...)` in `COALESCE(..., 0)` so accounts with no ledger activity do not produce `NULL` variance.
  2. Filtered `l.status = 'POSTED'` inside the `CASE` expression so reversed transactions never distort settled closing balances.
  3. Used `ABS(...) > 0.0001` tolerance in `HAVING` alongside `ROUND(..., 4)` in `vw_account_reconciliation` to prevent IEEE-754 binary float noise while still catching ₹0.01 discrepancies.

### 2.2 Self-Healing Locator & Flakiness Notes
- **Issue 1 (`billpay.htm` dynamic phone ID)**: ParaBank generates a dynamic UUID `id` and class (`phone-number-<uuid>`) on the phone input field on every page load.
  - **Human Fix**: Rejected brittle ID selectors; standardized on stable semantic attribute selector `input[name="payee.phoneNumber"]` in `BillPayPage.js`.
- **Issue 2 (AJAX-populated `<select>` dropdowns on `openaccount.htm` & `transfer.htm`)**: Clicking submit immediately after navigation raced against `services_proxy/bank/customers/{id}/accounts`.
  - **Human Fix**: Added `waitForSelectOptions(By)` in `BasePage.java` and `expect(locator.locator('option').first()).toBeAttached()` in Playwright `BillPayPage.js` — zero `Thread.sleep()` or `page.waitForTimeout()`.
- **Issue 3 (Public Demo `admin.htm` SOAP misconfiguration)**: External public testers left `parabank.parasoft.com` in `SOAP` mode with invalid `soapEndpoint=345`, causing HTTP 500 on `login.htm` and `overview.htm`.
  - **Human Fix**: Added `ensureParaBankJdbcMode()` in `BasePage.java` and `LoginPage.js` to verify `JDBC*` (`#accessMode4`) is active before registering isolated test customers.

---

## 3. Live Failure Triage Log (Human Sign-Off)

| Triage ID | Observed Failure | Root Cause Identified | Resolution / Disposition | Reviewer Sign-Off |
|---|---|---|---|---|
| **TR-01** | `ui-selenium-bdd` threw `InvalidArgumentException: get {url=/admin.htm}` | Maven Surefire passed empty string `<baseUrl></baseUrl>` when `-DbaseUrl` was omitted | Added `.isBlank()` guard in `DriverFactory.java` & `BasePage.java` + default `<properties>` in `pom.xml`; re-ran -> 5/5 passed | Approved |
| **TR-02** | `ui-playwright-js` `TC-02b` received HTTP `500` on `POST /billpay?accountId=99999999` | ParaBank server throws unhandled 500 instead of 400 on invalid `accountId` in `/billpay` | Verified `GET /accounts/99999999` returns `400`, asserted non-2xx rejection on `POST /billpay`, logged `FIN-105` in `BUG_REPORTS.md`; re-ran -> 3/3 passed | Approved |
| **TR-03** | `perf-jmeter` Stress step-up (40 users) observed `79.55%` errors (`350` HTTP `429`) | Cloudflare WAF edge rate-limiting on `parabank.parasoft.com` above ~33 req/s | Verified all 350 errors were `HTTP 429` in `results.jtl`; documented edge vs. origin DB lock remediation in `perf-jmeter/BOTTLENECK_ANALYSIS.md` | Approved |
