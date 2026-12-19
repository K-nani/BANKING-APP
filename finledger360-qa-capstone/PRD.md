# Product Requirements Document (PRD)
## FinLedger360 — Digital Banking, Ledger Reconciliation & Fraud ETL Validator (`PRD-QA-02`)

| Metadata | Value |
|---|---|
| **Document ID** | `PRD-QA-02` |
| **Product Name** | FinLedger360 Quality Engineering & Reconciliation Suite |
| **Target Domain** | Retail & Core Banking (BFSI), Settlement ETL, Ledger ACID Validation |
| **Target Systems Under Test** | ParaBank Digital Banking Portal (UI & REST API) + `banking_ledger.db` (SQLite/MySQL Ledger) |
| **Owner** | Principal BFSI Quality Engineering Architect & SDET Lead |

---

## 1. Problem Statement & Business Context
In digital banking and payment clearing, a front-end `"Transfer Successful"` banner provides zero assurance of financial correctness if:
1. Double-entry/ACID ledger invariants are broken by even ₹1 (`opening_bal + SUM(credit) - SUM(debit) != closing_bal`).
2. Concurrent fund transfers under load trigger race conditions, database lock contention, or connection-pool exhaustion.
3. Nightly settlement ETL pipelines ingest duplicate `txn_ref_id` records, drop orphan transactions lacking a valid `account_id`, or silently propagate `NULL` / negative transfer amounts.
4. High-value anomalous transfers (`> ₹1,00,000` or statistically exceeding `3-sigma`) bypass fraud monitoring thresholds.

**FinLedger360** unifies full-stack banking UI automation (Selenium BDD + Playwright JS), REST API verification (REST Assured), database fixture reconciliation (PyTest), stress engineering (JMeter), and batch settlement ETL validation (Python + SQL) into a single Jenkins CI/CD governance pipeline.

---

## 2. Core Financial Invariants (Non-Negotiable Acceptance Rules)
| Invariant ID | Rule Name | Mathematical / Relational Definition | Tolerance |
|---|---|---|---|
| **INV-01** | **ACID Balance Conservation** | `ABS(opening_bal + SUM(credit) - SUM(debit) - closing_bal) == 0` per `account_id` | `0.0001` (exact decimal) |
| **INV-02** | **Idempotency / Duplicate Guard** | `SELECT txn_ref_id FROM fact_ledger GROUP BY txn_ref_id HAVING COUNT(*) > 1` | `0` rows |
| **INV-03** | **Referential Integrity** | `LEFT JOIN dim_accounts WHERE a.account_id IS NULL` | `0` orphan rows |
| **INV-04** | **Domain & Null Integrity** | `txn_amount IS NOT NULL AND txn_amount > 0` for posted ledger entries | `0` violations |
| **INV-05** | **Fraud & Spike Telemetry** | Flag `txn_amount > 100000` or `|z_score| > 3.0` into audit & outlier log | 100% flagged |

---

## 3. Functional Requirements & Mandatory Core Scenarios (TC-01 to TC-07)

| Scenario ID | Layer & Toolchain | Priority | Functional Scope & Acceptance Criteria |
|---|---|---|---|
| **TC-01** | UI (`Selenium + TestNG + Cucumber BDD`) | **P0** | Open a new Savings account, transfer funds between accounts, and verify updated balances via Cucumber `Scenario Outline`, Hooks, `@smoke`/`@regression` tags, explicit waits (zero hard sleeps), and Log4j2 logs. |
| **TC-02** | UI (`Playwright JS`) | **P0** | Execute Bill Payment flow end-to-end plus negative insufficient-funds / invalid-account error validation; capture Playwright Trace Viewer archives, failure screenshots, and failure videos; include `{ request }` API-UI hybrid check. |
| **TC-03** | API (`REST Assured`) | **P0** | Validate `GET /customers/{id}/accounts`, `POST /transfer`, JSON/XML Schema & JsonPath extraction, CRUD chaining (`createAccount -> getAccounts -> transfer -> verifyBalance`), and negative `400`/`401`/`403`/`404` assertions. |
| **TC-04** | DB/API (`Python PyTest`) | **P1** | Use PyTest fixtures (`conftest.py`) and `@pytest.mark.parametrize` (`-m smoke`) to verify SQLite ledger persistence, debit/credit symmetry, and transaction status after transfers. |
| **TC-05** | Performance (`Apache JMeter`) | **P0** | Execute 15-user Load Thread Group + 40-user Stress step-up Thread Group on `/accounts/{id}` and `/transfer` with `${accountId}` correlation (JSON/Regex Extractor), CSV parameterization, Non-GUI HTML dashboard report, and bottleneck root-cause analysis. |
| **TC-06** | Data Quality (`Settlement ETL & SQL`) | **P0** | Run `settlement_etl.py` (`staging_txns -> fact_ledger`) and `ledger_reconciliation.sql`, enforcing INV-01 through INV-04 with 0 imbalances, 0 duplicates, and 0 orphans. |
| **TC-07** | AI & Security Audit | **P1** | Generate boundary test data (negative, zero, `99999.99`, `100000.00`, `100000.01`, `3-sigma` spikes) and verify outlier detection flags `> ₹1,00,000` spikes with human code-review sign-off in `AI_USAGE_LOG.md`. |

---

## 4. Non-Functional Requirements (NFRs)
1. **Zero Hard Sleeps**: `Thread.sleep()`, `time.sleep()`, and `page.waitForTimeout()` are strictly prohibited across all UI and API suites. All synchronization must use explicit conditions (`WebDriverWait`, Playwright auto-waiting / `expect`, JMeter timers/extractors).
2. **Performance SLAs**:
   - Load profile (15 concurrent threads): `p95 < 1,500 ms`, error rate `< 1.0%`.
   - Stress step-up profile (40 concurrent threads): identify saturation point, error threshold (`> 5%`), or DB lock/connection pool degradation and document root-cause remediation.
3. **Auditability & Classic Editorial Reporting**: Any HTML ledger reconciliation report must follow the classic BFSI institutional design (`UI_UX.md`) using `"Times New Roman", Times, serif` typography and high-contrast ivory/ink tables.
4. **CI/CD Reproducibility**: Full pipeline orchestration via `Jenkinsfile` (`Build -> Test -> JMeter -> SQL -> Archive Reports`) with deterministic non-zero exit codes on invariant failures.
