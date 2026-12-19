"""TC-04: PyTest DB fixture reconciliation & ACID constraint tests."""

from __future__ import annotations

import sqlite3
import pytest


@pytest.mark.smoke
@pytest.mark.parametrize(
    "txn_ref,expected_status,min_amount",
    [
        ("TXN-1001", "POSTED", 100.00),
        ("TXN-1002", "POSTED", 100.00),
        ("TXN-1003", "POSTED", 100000.00),
    ],
)
def test_ledger_entry_persisted(ledger_db: sqlite3.Connection, txn_ref: str, expected_status: str, min_amount: float) -> None:
    """Verify settled transaction rows exist with expected POSTED status and positive amounts."""
    row = ledger_db.execute(
        "SELECT txn_ref_id, status, txn_amount FROM fact_ledger WHERE txn_ref_id = ?",
        (txn_ref,),
    ).fetchone()
    assert row is not None, f"Missing ledger row for {txn_ref}"
    assert row["status"] == expected_status
    assert row["txn_amount"] >= min_amount


@pytest.mark.smoke
def test_atomic_transfer_preserves_acid_balance(ledger_db: sqlite3.Connection, post_atomic_transfer) -> None:
    """Verify transfer creates balanced DEBIT/CREDIT rows and zero reconciliation variance."""
    post_atomic_transfer("TXN-LIVE-2001", "ACC-1001", "ACC-1002", 750.50)

    posted = ledger_db.execute(
        "SELECT txn_ref_id, txn_type, txn_amount FROM fact_ledger WHERE txn_ref_id LIKE 'TXN-LIVE-2001-%' ORDER BY txn_type"
    ).fetchall()
    assert len(posted) == 2
    assert posted[0]["txn_type"] == "CREDIT" and posted[0]["txn_amount"] == 750.50
    assert posted[1]["txn_type"] == "DEBIT" and posted[1]["txn_amount"] == 750.50

    imbalances = ledger_db.execute(
        "SELECT account_id, variance FROM vw_account_reconciliation WHERE ABS(variance) > 0.0001"
    ).fetchall()
    assert imbalances == [], f"ACID ledger imbalance detected: {[dict(r) for r in imbalances]}"


@pytest.mark.regression
def test_duplicate_txn_ref_rejected_by_unique_constraint(ledger_db: sqlite3.Connection) -> None:
    """Verify idempotency guard prevents duplicate txn_ref_id rows in fact_ledger."""
    with pytest.raises(sqlite3.IntegrityError):
        ledger_db.execute(
            """
            INSERT INTO fact_ledger
            (txn_ref_id, account_id, txn_type, txn_amount, currency, channel, status, settled_at, batch_id)
            VALUES ('TXN-1001', 'ACC-1001', 'DEBIT', 500.00, 'INR', 'API_TRANSFER', 'POSTED', '2026-12-17T00:00:00Z', 'BATCH-DUP')
            """
        )


@pytest.mark.regression
def test_orphan_account_rejected_by_foreign_key(ledger_db: sqlite3.Connection) -> None:
    """Verify referential integrity blocks transactions targeting non-existent accounts."""
    with pytest.raises(sqlite3.IntegrityError):
        ledger_db.execute(
            """
            INSERT INTO fact_ledger
            (txn_ref_id, account_id, txn_type, txn_amount, currency, channel, status, settled_at, batch_id)
            VALUES ('TXN-ORPHAN-999', 'ACC-UNKNOWN', 'CREDIT', 100.00, 'INR', 'API_TRANSFER', 'POSTED', '2026-12-17T00:00:00Z', 'BATCH-ORPHAN')
            """
        )


@pytest.mark.etl
def test_high_value_spike_outlier_flagged(ledger_db: sqlite3.Connection) -> None:
    """TC-07 parity: transactions > INR 1,00,000 must be flagged as high-value outliers."""
    outliers = ledger_db.execute(
        "SELECT txn_ref_id, txn_amount, is_high_value_outlier FROM fact_ledger WHERE txn_amount > 100000"
    ).fetchall()
    assert len(outliers) == 1
    assert outliers[0]["txn_ref_id"] == "TXN-1003"
    assert outliers[0]["is_high_value_outlier"] == 1
