"""PyTest SQLite ledger fixture aligning with DATABASE_SCHEMA.md."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import pytest

SCHEMA_DDL = """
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
"""


@pytest.fixture
def ledger_db(tmp_path: Path) -> sqlite3.Connection:
    """Provide an isolated, seeded SQLite ledger DB for reconciliation tests."""
    db_path = tmp_path / "finledger_pytest.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_DDL)

    now = datetime.now(timezone.utc).isoformat()
    accounts = [
        ("ACC-1001", "CUST-12212", "CHECKING", "INR", 50000.00, 48500.00, "ACTIVE", now),
        ("ACC-1002", "CUST-12212", "SAVINGS", "INR", 25000.00, 26500.00, "ACTIVE", now),
        ("ACC-1003", "CUST-12212", "SAVINGS", "INR", 150000.00, 275000.00, "ACTIVE", now),
    ]
    conn.executemany(
        """
        INSERT INTO dim_accounts
        (account_id, customer_id, account_type, currency, opening_bal, closing_bal, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        accounts,
    )

    txns = [
        ("TXN-1001", "ACC-1001", "ACC-1002", "DEBIT", 1500.00, "INR", "UI_TRANSFER", "POSTED", 0, 0.12, now, "BATCH-01"),
        ("TXN-1002", "ACC-1002", "ACC-1001", "CREDIT", 1500.00, "INR", "UI_TRANSFER", "POSTED", 0, 0.12, now, "BATCH-01"),
        ("TXN-1003", "ACC-1003", "EXT-CORP", "CREDIT", 125000.00, "INR", "API_TRANSFER", "POSTED", 1, 3.45, now, "BATCH-01"),
    ]
    conn.executemany(
        """
        INSERT INTO fact_ledger
        (txn_ref_id, account_id, counterparty_account_id, txn_type, txn_amount, currency, channel, status, is_high_value_outlier, z_score, settled_at, batch_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        txns,
    )
    conn.commit()
    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture
def post_atomic_transfer(ledger_db: sqlite3.Connection) -> Callable[[str, str, str, float], None]:
    """Simulate an atomic double-entry transfer between two dim_accounts rows."""

    def _transfer(ref_prefix: str, from_acct: str, to_acct: str, amount: float) -> None:
        now = datetime.now(timezone.utc).isoformat()
        is_outlier = 1 if amount > 100000.0 else 0
        with ledger_db:
            ledger_db.execute(
                """
                INSERT INTO fact_ledger
                (txn_ref_id, account_id, counterparty_account_id, txn_type, txn_amount, currency, channel, status, is_high_value_outlier, z_score, settled_at, batch_id)
                VALUES (?, ?, ?, 'DEBIT', ?, 'INR', 'API_TRANSFER', 'POSTED', ?, 0.0, ?, 'BATCH-LIVE')
                """,
                (f"{ref_prefix}-DR", from_acct, to_acct, amount, is_outlier, now),
            )
            ledger_db.execute(
                """
                INSERT INTO fact_ledger
                (txn_ref_id, account_id, counterparty_account_id, txn_type, txn_amount, currency, channel, status, is_high_value_outlier, z_score, settled_at, batch_id)
                VALUES (?, ?, ?, 'CREDIT', ?, 'INR', 'API_TRANSFER', 'POSTED', ?, 0.0, ?, 'BATCH-LIVE')
                """,
                (f"{ref_prefix}-CR", to_acct, from_acct, amount, is_outlier, now),
            )
            ledger_db.execute(
                "UPDATE dim_accounts SET closing_bal = ROUND(closing_bal - ?, 2) WHERE account_id = ?",
                (amount, from_acct),
            )
            ledger_db.execute(
                "UPDATE dim_accounts SET closing_bal = ROUND(closing_bal + ?, 2) WHERE account_id = ?",
                (amount, to_acct),
            )

    return _transfer
