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
