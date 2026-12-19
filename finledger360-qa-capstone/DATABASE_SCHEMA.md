# Database Schema Specification (`DATABASE_SCHEMA.md`)
## FinLedger360 — Core Banking & Settlement Ledger Data Model

This document defines the canonical relational schema for `banking_ledger.db` (SQLite 3.50+ / MySQL 8.0+ compatible DDL) shared across `etl-ledger-checks/` and `py-pytest-suite/`.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    dim_accounts ||--o{ fact_ledger : "account_id (1:N)"
    dim_accounts ||--o{ staging_txns : "staged against (1:N)"
    staging_txns ||--o| fact_ledger : "settled via txn_ref_id"
    etl_audit_log }o--|| fact_ledger : "audits batch_id"

    dim_accounts {
        TEXT account_id PK "e.g. ACC-1001"
        TEXT customer_id "e.g. CUST-12212"
        TEXT account_type "CHECKING | SAVINGS | LOAN"
        TEXT currency "Default INR"
        NUMERIC opening_bal "Start-of-day balance"
        NUMERIC closing_bal "End-of-day reconciled balance"
        TEXT status "ACTIVE | FROZEN | CLOSED"
        TEXT created_at "ISO-8601 UTC timestamp"
    }

    staging_txns {
        INTEGER staging_id PK "Auto-increment surrogate key"
        TEXT txn_ref_id "External payment/transfer reference"
        TEXT account_id "Source/target account"
        TEXT counterparty_account_id "Optional peer account"
        TEXT txn_type "CREDIT | DEBIT"
        NUMERIC txn_amount "Raw staged amount (nullable in raw feed)"
        TEXT currency "Default INR"
        TEXT channel "UI_TRANSFER | API_TRANSFER | BILL_PAY | BATCH_SETTLEMENT"
        TEXT status "PENDING | POSTED | REJECTED | FLAGGED"
        TEXT txn_timestamp "ISO-8601 UTC timestamp"
        TEXT batch_id "ETL batch identifier"
    }

    fact_ledger {
        INTEGER ledger_id PK "Auto-increment surrogate key"
        TEXT txn_ref_id UK "Unique settled transaction reference"
        TEXT account_id FK "References dim_accounts(account_id)"
        TEXT counterparty_account_id "Optional peer account"
        TEXT txn_type "CREDIT | DEBIT"
        NUMERIC txn_amount "Strictly > 0"
        TEXT currency "Default INR"
        TEXT channel "Originating channel"
        TEXT status "POSTED | REVERSED"
        INTEGER is_high_value_outlier "1 if > 100000 INR or |z| > 3.0"
        REAL z_score "Statistical Z-score within batch"
        TEXT settled_at "ISO-8601 UTC settlement timestamp"
        TEXT batch_id "ETL batch identifier"
    }

    etl_audit_log {
        INTEGER audit_id PK "Auto-increment key"
        TEXT batch_id "ETL batch identifier"
        TEXT check_name "LEDGER_IMBALANCE | DUPLICATE_TXN | ORPHAN_ACCOUNT | NULL_OR_NEG_AMOUNT | HIGH_VALUE_SPIKE"
        TEXT check_status "PASS | FAIL | WARN"
        INTEGER violation_count "Count of offending rows"
        TEXT details "Human-readable audit summary"
        TEXT executed_at "ISO-8601 UTC timestamp"
    }
```

---

## 2. Canonical DDL (SQLite 3.50+)

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS dim_accounts (
    account_id   TEXT PRIMARY KEY,
    customer_id  TEXT NOT NULL,
    account_type TEXT NOT NULL CHECK (account_type IN ('CHECKING', 'SAVINGS', 'LOAN')),
    currency     TEXT NOT NULL DEFAULT 'INR',
    opening_bal  NUMERIC NOT NULL CHECK (opening_bal >= 0),
    closing_bal  NUMERIC NOT NULL CHECK (closing_bal >= 0),
    status       TEXT NOT NULL CHECK (status IN ('ACTIVE', 'FROZEN', 'CLOSED')),
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS staging_txns (
    staging_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    txn_ref_id              TEXT NOT NULL,
    account_id              TEXT NOT NULL,
    counterparty_account_id TEXT,
    txn_type                TEXT NOT NULL CHECK (txn_type IN ('CREDIT', 'DEBIT')),
    txn_amount              NUMERIC,
    currency                TEXT NOT NULL DEFAULT 'INR',
    channel                 TEXT NOT NULL CHECK (channel IN ('UI_TRANSFER', 'API_TRANSFER', 'BILL_PAY', 'BATCH_SETTLEMENT')),
    status                  TEXT NOT NULL CHECK (status IN ('PENDING', 'POSTED', 'REJECTED', 'FLAGGED')),
    txn_timestamp           TEXT NOT NULL,
    batch_id                TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_ledger (
    ledger_id               INTEGER PRIMARY KEY AUTOINCREMENT,
    txn_ref_id              TEXT NOT NULL UNIQUE,
    account_id              TEXT NOT NULL,
    counterparty_account_id TEXT,
    txn_type                TEXT NOT NULL CHECK (txn_type IN ('CREDIT', 'DEBIT')),
    txn_amount              NUMERIC NOT NULL CHECK (txn_amount > 0),
    currency                TEXT NOT NULL DEFAULT 'INR',
    channel                 TEXT NOT NULL,
    status                  TEXT NOT NULL CHECK (status IN ('POSTED', 'REVERSED')),
    is_high_value_outlier   INTEGER NOT NULL DEFAULT 0 CHECK (is_high_value_outlier IN (0, 1)),
    z_score                 REAL NOT NULL DEFAULT 0.0,
    settled_at              TEXT NOT NULL,
    batch_id                TEXT NOT NULL,
    FOREIGN KEY (account_id) REFERENCES dim_accounts(account_id)
);

CREATE TABLE IF NOT EXISTS etl_audit_log (
    audit_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id        TEXT NOT NULL,
    check_name      TEXT NOT NULL,
    check_status    TEXT NOT NULL CHECK (check_status IN ('PASS', 'FAIL', 'WARN')),
    violation_count INTEGER NOT NULL DEFAULT 0,
    details         TEXT,
    executed_at     TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_fact_ledger_account ON fact_ledger(account_id);
CREATE INDEX IF NOT EXISTS idx_fact_ledger_batch   ON fact_ledger(batch_id);
CREATE INDEX IF NOT EXISTS idx_staging_batch       ON staging_txns(batch_id);
```

---

## 3. Reconciliation Views & ACID Invariant Queries

```sql
CREATE VIEW IF NOT EXISTS vw_account_reconciliation AS
SELECT
    a.account_id,
    a.customer_id,
    a.account_type,
    a.opening_bal,
    ROUND(COALESCE(SUM(CASE WHEN l.txn_type = 'CREDIT' AND l.status = 'POSTED' THEN l.txn_amount ELSE 0 END), 0), 2) AS total_credit,
    ROUND(COALESCE(SUM(CASE WHEN l.txn_type = 'DEBIT'  AND l.status = 'POSTED' THEN l.txn_amount ELSE 0 END), 0), 2) AS total_debit,
    a.closing_bal,
    ROUND(
        a.opening_bal
        + COALESCE(SUM(CASE WHEN l.txn_type = 'CREDIT' AND l.status = 'POSTED' THEN l.txn_amount ELSE 0 END), 0)
        - COALESCE(SUM(CASE WHEN l.txn_type = 'DEBIT'  AND l.status = 'POSTED' THEN l.txn_amount ELSE 0 END), 0)
        - a.closing_bal,
        4
    ) AS variance
FROM dim_accounts a
LEFT JOIN fact_ledger l ON a.account_id = l.account_id
GROUP BY a.account_id, a.customer_id, a.account_type, a.opening_bal, a.closing_bal;
```
