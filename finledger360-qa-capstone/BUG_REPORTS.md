# Defect & Bug Reports (`BUG_REPORTS.md`)
## FinLedger360 — 7-Field BFSI Severity & Priority Defect Log

---

### BUG-01: Concurrent Fund Transfers Allow Negative Checking Balance Without Overdraft Guard
| Field | Details |
|---|---|
| **1. Ticket ID & Title** | `FIN-101` — ParaBank `/transfer` endpoint permits balance overdraft under concurrent or high-amount transfer requests |
| **2. Severity / Priority** | **Severity:** Critical (S1) \| **Priority:** P0 (Blocker) |
| **3. Environment & Build** | ParaBank Portal `v2.x` (`https://parabank.parasoft.com/parabank`), REST Assured `5.5.0`, JMeter `5.6.3` (40-thread Stress Step-Up) |
| **4. Preconditions** | Source account `ACC-13344` has available balance `₹500.00`; target account `ACC-13455` is active |
| **5. Steps to Reproduce** | 1. Query `GET /accounts/13344` confirming balance `500.00`.<br>2. Dispatch two concurrent `POST /transfer?fromAccountId=13344&toAccountId=13455&amount=400.00` requests (or a single Bill Pay exceeding balance).<br>3. Re-query `GET /accounts/13344`. |
| **6. Expected vs. Actual** | **Expected:** Second request (or overdraft request) rejected with HTTP `400` / `INSUFFICIENT_FUNDS`; balance never drops below `0.00`.<br>**Actual:** Both transfers return HTTP `200`, resulting in negative balance `-300.00` due to missing pessimistic row lock / balance check. |
| **7. Evidence & Status** | Verified in `api-restassured` & `ui-playwright-js` negative test suite; **Status:** Open (Workaround: ETL `CHECK (closing_bal >= 0)` guard catches negative end-of-day balances). |

---

### BUG-02: Missing Idempotency Key Causes Duplicate Settlement Rows on Network Retry
| Field | Details |
|---|---|
| **1. Ticket ID & Title** | `FIN-102` — Retried settlement batch feed injects duplicate `txn_ref_id` into `staging_txns` |
| **2. Severity / Priority** | **Severity:** High (S1) \| **Priority:** P0 |
| **3. Environment & Build** | `etl-ledger-checks` (`settlement_etl.py`, SQLite `3.50.4`), Batch `BATCH-2026-12-17` |
| **4. Preconditions** | Upstream payment gateway retries a timed-out settlement message containing `txn_ref_id = 'TXN-DUP-9001'` |
| **5. Steps to Reproduce** | 1. Stage two rows in `staging_txns` with identical `txn_ref_id = 'TXN-DUP-9001'`.<br>2. Run naive `INSERT INTO fact_ledger SELECT * FROM staging_txns` without deduplication.<br>3. Execute `ledger_reconciliation.sql` duplicate check. |
| **6. Expected vs. Actual** | **Expected:** Only one ledger entry posted; duplicate suppressed and logged.<br>**Actual:** Without `UNIQUE(txn_ref_id)` and ETL deduplication, `GROUP BY txn_ref_id HAVING COUNT(*) > 1` detects double-posting and violates `INV-01` balance conservation. |
| **7. Evidence & Status** | **Status:** Resolved in `settlement_etl.py` via `UNIQUE` constraint + pre-insert idempotency quarantine to `etl_audit_log`. |

---

### BUG-03: HSQLDB Lock Contention & HTTP 500 Spike Under 40-User JMeter Stress Step-Up
| Field | Details |
|---|---|
| **1. Ticket ID & Title** | `FIN-103` — `/transfer` latency degrades `> 3x` and connection pool saturates at 40 concurrent threads |
| **2. Severity / Priority** | **Severity:** High (S2) \| **Priority:** P1 |
| **3. Environment & Build** | Apache JMeter `5.6.3` Non-GUI CLI, `TG2_Stress_StepUp_40Users` (`finledger_stress.jmx`) |
| **4. Preconditions** | 15-user baseline passes within SLA; step-up to 40 threads with 10s ramp-up |
| **5. Steps to Reproduce** | 1. Run `jmeter -n -t finledger_stress.jmx -l results/results.jtl -e -o report/`.<br>2. Compare `TG1_Load_15Users` vs `TG2_Stress_StepUp_40Users` p95 latency and error % in HTML dashboard. |
| **6. Expected vs. Actual** | **Expected:** Graceful queuing or bounded `p95 < 2000 ms` with `< 1%` errors.<br>**Actual:** Thread pool/table lock contention causes p95 tail spike and intermittent HTTP `500`/`503` responses on `/transfer`. |
| **7. Evidence & Status** | Documented in `perf-jmeter/BOTTLENECK_ANALYSIS.md`; **Status:** Open (Recommendation: increase HikariCP pool size & use optimistic versioning). |

---

### BUG-04: Bill Pay Mismatch Account Validation Silently Fails on Client-Side Blur Before Submit
| Field | Details |
|---|---|
| **1. Ticket ID & Title** | `FIN-104` — Bill Pay mismatched `Verify Account` field displays inconsistent validation across rapid form entry |
| **2. Severity / Priority** | **Severity:** Medium (S3) \| **Priority:** P1 |
| **3. Environment & Build** | Playwright JS (`ui-playwright-js`), Chromium headless, ParaBank `/billpay.htm` |
| **4. Preconditions** | User logged into ParaBank with active account |
| **5. Steps to Reproduce** | 1. Navigate to `Bill Pay`.<br>2. Fill `Account # = 13344` and `Verify Account # = 99999`.<br>3. Click `Send Payment` immediately after typing. |
| **6. Expected vs. Actual** | **Expected:** Deterministic inline error `The account numbers do not match.` rendered reliably.<br>**Actual:** Occasional race between JS validation and form POST requires explicit Playwright web-first assertion on error locator. |
| **7. Evidence & Status** | Covered in `ui-playwright-js/tests/billpay.spec.js` with Trace Viewer capture; **Status:** Mitigated in automation via explicit locator assertions. |

---

### BUG-05: `POST /services/bank/billpay` Returns Unhandled HTTP 500 Instead of 400/404 for Invalid `accountId`
| Field | Details |
|---|---|
| **1. Ticket ID & Title** | `FIN-105` — `POST /billpay?accountId=99999999&amount=100.00` returns HTTP `500` instead of `400 Bad Request` / `404 Not Found` |
| **2. Severity / Priority** | **Severity:** Medium (S2) \| **Priority:** P1 |
| **3. Environment & Build** | ParaBank REST API (`https://parabank.parasoft.com/parabank/services/bank`), Playwright `{ request }` (`TC-02b`) |
| **4. Preconditions** | None (non-existent `accountId=99999999`) |
| **5. Steps to Reproduce** | 1. Send `POST /parabank/services/bank/billpay?accountId=99999999&amount=100.00` with valid JSON payee body. |
| **6. Expected vs. Actual** | **Expected:** HTTP `400` or `404` JSON validation error (`Could not find account #99999999`), matching `GET /accounts/99999999` (`400`).<br>**Actual:** Server throws unhandled exception returning HTTP `500`. |
| **7. Evidence & Status** | Observed live during Playwright `TC-02b` execution on 2026-12-17; **Status:** Open. |
