"""FinLedger360 Settlement ETL & ACID Ledger Reconciliation Runner (TC-06 & TC-07)."""

from __future__ import annotations

import argparse
import html
import math
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = BASE_DIR / "schema.sql"
RECON_SQL_PATH = BASE_DIR / "ledger_reconciliation.sql"
DEFAULT_DB_PATH = BASE_DIR / "banking_ledger.db"
REPORT_PATH = BASE_DIR / "reconciliation_report.html"
BATCH_ID = "BATCH-2026-12-17"


def seed_source_and_staging(conn: sqlite3.Connection) -> None:
    """Seed dim_accounts and staging_txns with valid, boundary, spike, and malformed test rows."""
    now = datetime.now(timezone.utc).isoformat()
    accounts = [
        ("ACC-1001", "CUST-12212", "CHECKING", "INR", 125000.00, 125000.00, "ACTIVE", now),
        ("ACC-1002", "CUST-12212", "SAVINGS", "INR", 85000.00, 85000.00, "ACTIVE", now),
        ("ACC-1003", "CUST-12213", "CHECKING", "INR", 420000.00, 420000.00, "ACTIVE", now),
        ("ACC-1004", "CUST-12214", "SAVINGS", "INR", 55000.00, 55000.00, "ACTIVE", now),
        ("ACC-1005", "CUST-12215", "CHECKING", "INR", 30000.00, 30000.00, "ACTIVE", now),
    ]
    conn.executemany(
        """
        INSERT INTO dim_accounts
        (account_id, customer_id, account_type, currency, opening_bal, closing_bal, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        accounts,
    )

    staging_rows = [
        # Normal operational transfers & bill payments
        ("TXN-3001", "ACC-1001", "ACC-1002", "DEBIT", 4500.00, "UI_TRANSFER", "PENDING", now),
        ("TXN-3002", "ACC-1002", "ACC-1001", "CREDIT", 4500.00, "UI_TRANSFER", "PENDING", now),
        ("TXN-3003", "ACC-1001", "UTIL-TNEB", "DEBIT", 1850.50, "BILL_PAY", "PENDING", now),
        ("TXN-3004", "ACC-1002", "EXT-SAL", "CREDIT", 12500.00, "BATCH_SETTLEMENT", "PENDING", now),
        ("TXN-3005", "ACC-1004", "ACC-1005", "DEBIT", 3200.00, "API_TRANSFER", "PENDING", now),
        ("TXN-3006", "ACC-1005", "ACC-1004", "CREDIT", 3200.00, "API_TRANSFER", "PENDING", now),
        ("TXN-3007", "ACC-1004", "UTIL-AIR", "DEBIT", 999.00, "BILL_PAY", "PENDING", now),
        ("TXN-3008", "ACC-1005", "EXT-REF", "CREDIT", 1450.00, "BATCH_SETTLEMENT", "PENDING", now),
        ("TXN-3009", "ACC-1001", "EXT-DIV", "CREDIT", 2100.00, "BATCH_SETTLEMENT", "PENDING", now),
        ("TXN-3010", "ACC-1002", "UTIL-GAS", "DEBIT", 1125.00, "BILL_PAY", "PENDING", now),
        # Boundary values around INR 1,00,000 threshold (TC-07)
        ("TXN-3011", "ACC-1003", "EXT-VEND", "DEBIT", 99999.99, "API_TRANSFER", "PENDING", now),
        ("TXN-3012", "ACC-1003", "EXT-TREAS", "CREDIT", 100000.00, "BATCH_SETTLEMENT", "PENDING", now),
        ("TXN-3013", "ACC-1003", "EXT-WIRE", "CREDIT", 250000.00, "API_TRANSFER", "PENDING", now),
        # Malformed / anomalous staging rows quarantined by ETL validation rules
        ("TXN-3001", "ACC-1001", "ACC-1002", "DEBIT", 4500.00, "UI_TRANSFER", "PENDING", now),   # Duplicate txn_ref_id
        ("TXN-ORPHAN-1", "ACC-9999", "ACC-1001", "CREDIT", 700.00, "API_TRANSFER", "PENDING", now),  # Orphan account
        ("TXN-NULL-1", "ACC-1001", "EXT-X", "DEBIT", None, "BILL_PAY", "PENDING", now),         # NULL amount
        ("TXN-NEG-1", "ACC-1002", "EXT-Y", "DEBIT", -250.00, "API_TRANSFER", "PENDING", now),   # Negative amount
    ]
    conn.executemany(
        """
        INSERT INTO staging_txns
        (txn_ref_id, account_id, counterparty_account_id, txn_type, txn_amount, channel, status, txn_timestamp, batch_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], BATCH_ID) for r in staging_rows],
    )
    conn.commit()


def run_settlement_etl(conn: sqlite3.Connection) -> dict[str, int]:
    """Validate staging_txns, quarantine bad rows, compute Z-scores, and settle fact_ledger."""
    now = datetime.now(timezone.utc).isoformat()
    valid_accounts = {
        r["account_id"] for r in conn.execute("SELECT account_id FROM dim_accounts").fetchall()
    }
    existing_refs = {
        r["txn_ref_id"] for r in conn.execute("SELECT txn_ref_id FROM fact_ledger").fetchall()
    }

    staged = conn.execute(
        "SELECT * FROM staging_txns WHERE batch_id = ? ORDER BY staging_id",
        (BATCH_ID,),
    ).fetchall()

    accepted: list[sqlite3.Row] = []
    quarantine_counts = {
        "QUARANTINED_NULL_OR_NEG": 0,
        "QUARANTINED_DUPLICATE": 0,
        "QUARANTINED_ORPHAN": 0,
    }

    for row in staged:
        amt = row["txn_amount"]
        ref = row["txn_ref_id"]
        acct = row["account_id"]

        if amt is None or float(amt) <= 0:
            quarantine_counts["QUARANTINED_NULL_OR_NEG"] += 1
            conn.execute(
                "UPDATE staging_txns SET status = 'REJECTED' WHERE staging_id = ?",
                (row["staging_id"],),
            )
            conn.execute(
                """
                INSERT INTO etl_audit_log (batch_id, check_name, check_status, violation_count, details, executed_at)
                VALUES (?, 'STAGING_NULL_OR_NEG_QUARANTINE', 'WARN', 1, ?, ?)
                """,
                (BATCH_ID, f"Rejected {ref}: invalid txn_amount={amt}", now),
            )
            continue

        if ref in existing_refs:
            quarantine_counts["QUARANTINED_DUPLICATE"] += 1
            conn.execute(
                "UPDATE staging_txns SET status = 'REJECTED' WHERE staging_id = ?",
                (row["staging_id"],),
            )
            conn.execute(
                """
                INSERT INTO etl_audit_log (batch_id, check_name, check_status, violation_count, details, executed_at)
                VALUES (?, 'STAGING_DUPLICATE_QUARANTINE', 'WARN', 1, ?, ?)
                """,
                (BATCH_ID, f"Rejected duplicate txn_ref_id={ref}", now),
            )
            continue

        if acct not in valid_accounts:
            quarantine_counts["QUARANTINED_ORPHAN"] += 1
            conn.execute(
                "UPDATE staging_txns SET status = 'REJECTED' WHERE staging_id = ?",
                (row["staging_id"],),
            )
            conn.execute(
                """
                INSERT INTO etl_audit_log (batch_id, check_name, check_status, violation_count, details, executed_at)
                VALUES (?, 'STAGING_ORPHAN_QUARANTINE', 'WARN', 1, ?, ?)
                """,
                (BATCH_ID, f"Rejected orphan {ref}: missing account_id={acct}", now),
            )
            continue

        existing_refs.add(ref)
        accepted.append(row)

    amounts = [float(r["txn_amount"]) for r in accepted]
    mean_amt = sum(amounts) / len(amounts) if amounts else 0.0
    variance = sum((a - mean_amt) ** 2 for a in amounts) / len(amounts) if amounts else 0.0
    std_dev = math.sqrt(variance)

    outlier_count = 0
    for row in accepted:
        amt = float(row["txn_amount"])
        z = (amt - mean_amt) / std_dev if std_dev > 0 else 0.0
        is_outlier = 1 if (amt > 100000.0 or abs(z) > 3.0) else 0
        if is_outlier:
            outlier_count += 1

        conn.execute(
            """
            INSERT INTO fact_ledger
            (txn_ref_id, account_id, counterparty_account_id, txn_type, txn_amount, currency, channel, status, is_high_value_outlier, z_score, settled_at, batch_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'POSTED', ?, ?, ?, ?)
            """,
            (
                row["txn_ref_id"],
                row["account_id"],
                row["counterparty_account_id"],
                row["txn_type"],
                amt,
                row["currency"],
                row["channel"],
                is_outlier,
                round(z, 4),
                now,
                BATCH_ID,
            ),
        )
        conn.execute(
            "UPDATE staging_txns SET status = ? WHERE staging_id = ?",
            ("FLAGGED" if is_outlier else "POSTED", row["staging_id"]),
        )
        delta = amt if row["txn_type"] == "CREDIT" else -amt
        conn.execute(
            "UPDATE dim_accounts SET closing_bal = ROUND(closing_bal + ?, 2) WHERE account_id = ?",
            (delta, row["account_id"]),
        )

    conn.commit()
    return {
        "staged_total": len(staged),
        "settled_total": len(accepted),
        "outlier_flagged": outlier_count,
        **quarantine_counts,
    }


def run_reconciliation_checks(conn: sqlite3.Connection) -> tuple[list[dict[str, Any]], bool]:
    """Execute SQL statements from ledger_reconciliation.sql and audit results."""
    now = datetime.now(timezone.utc).isoformat()
    sql_text = RECON_SQL_PATH.read_text(encoding="utf-8")
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]

    check_names = [
        "LEDGER_IMBALANCE",
        "DUPLICATE_TXN",
        "ORPHAN_ACCOUNT",
        "NULL_OR_NEG_AMOUNT",
        "HIGH_VALUE_SPIKE",
    ]
    results: list[dict[str, Any]] = []
    hard_failure = False

    for name, stmt in zip(check_names, statements):
        rows = [dict(r) for r in conn.execute(stmt).fetchall()]
        if name == "HIGH_VALUE_SPIKE":
            status = "WARN" if rows else "PASS"
        else:
            status = "FAIL" if rows else "PASS"
            if rows:
                hard_failure = True

        conn.execute(
            """
            INSERT INTO etl_audit_log (batch_id, check_name, check_status, violation_count, details, executed_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (BATCH_ID, name, status, len(rows), f"{len(rows)} row(s) returned", now),
        )
        results.append({"check_name": name, "status": status, "count": len(rows), "rows": rows})

    conn.commit()
    return results, hard_failure


def render_html_report(
    conn: sqlite3.Connection,
    stats: dict[str, int],
    checks: list[dict[str, Any]],
) -> None:
    """Generate classic institutional banking HTML ledger report (Times New Roman, anti-AI-slop)."""
    recon_rows = conn.execute("SELECT * FROM vw_account_reconciliation ORDER BY account_id").fetchall()
    outlier_rows = conn.execute(
        "SELECT txn_ref_id, account_id, txn_type, txn_amount, z_score, channel FROM fact_ledger WHERE is_high_value_outlier = 1 ORDER BY txn_amount DESC"
    ).fetchall()
    audit_rows = conn.execute(
        "SELECT check_name, check_status, violation_count, details FROM etl_audit_log ORDER BY audit_id"
    ).fetchall()

    acct_trs = "\n".join(
        f"""        <tr>
            <td class="mono-id">{html.escape(r['account_id'])}</td>
            <td class="mono-id">{html.escape(r['customer_id'])}</td>
            <td>{html.escape(r['account_type'])}</td>
            <td class="amount">{r['opening_bal']:,.2f}</td>
            <td class="amount credit">{r['total_credit']:,.2f}</td>
            <td class="amount debit">{r['total_debit']:,.2f}</td>
            <td class="amount">{r['closing_bal']:,.2f}</td>
            <td class="amount">{r['variance']:,.4f}</td>
        </tr>"""
        for r in recon_rows
    )

    check_trs = "\n".join(
        f"""        <tr>
            <td class="mono-id">{html.escape(c['check_name'])}</td>
            <td><span class="{'status-pass' if c['status'] == 'PASS' else ('status-warn' if c['status'] == 'WARN' else 'status-fail')}">{c['status']}</span></td>
            <td class="amount">{c['count']}</td>
            <td>{'Zero ACID violations' if c['count'] == 0 else html.escape(str(c['rows']))}</td>
        </tr>"""
        for c in checks
    )

    outlier_trs = "\n".join(
        f"""        <tr>
            <td class="mono-id">{html.escape(o['txn_ref_id'])}</td>
            <td class="mono-id">{html.escape(o['account_id'])}</td>
            <td>{html.escape(o['txn_type'])}</td>
            <td>{html.escape(o['channel'])}</td>
            <td class="amount debit">{o['txn_amount']:,.2f}</td>
            <td class="amount">{o['z_score']:.3f}</td>
        </tr>"""
        for o in outlier_rows
    )

    quarantine_trs = "\n".join(
        f"""        <tr>
            <td class="mono-id">{html.escape(a['check_name'])}</td>
            <td><span class="{'status-pass' if a['check_status'] == 'PASS' else ('status-warn' if a['check_status'] == 'WARN' else 'status-fail')}">{html.escape(a['check_status'])}</span></td>
            <td class="amount">{a['violation_count']}</td>
            <td>{html.escape(a['details'] or '')}</td>
        </tr>"""
        for a in audit_rows
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>FinLedger360 — Daily Settlement &amp; ACID Ledger Reconciliation Statement</title>
<style>
  body {{
    font-family: "Times New Roman", Times, serif;
    background-color: #FAF9F6;
    color: #1A1A1A;
    line-height: 1.55;
    max-width: 1120px;
    margin: 0 auto;
    padding: 32px 24px;
  }}
  header {{
    border-bottom: 2px solid #1B365D;
    padding-bottom: 14px;
    margin-bottom: 24px;
  }}
  h1 {{
    color: #111111;
    font-size: 26px;
    margin: 0 0 6px 0;
    font-weight: 700;
  }}
  h2 {{
    color: #1B365D;
    font-size: 18px;
    margin: 28px 0 10px 0;
    border-bottom: 1px solid #D4D4D4;
    padding-bottom: 4px;
  }}
  .meta {{
    color: #4A4A4A;
    font-size: 14px;
  }}
  .summary-strip {{
    background: #FFFFFF;
    border: 1px solid #D4D4D4;
    padding: 14px 18px;
    margin-bottom: 24px;
    display: flex;
    justify-content: space-between;
    gap: 16px;
  }}
  .summary-item strong {{
    display: block;
    font-size: 12px;
    color: #4A4A4A;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }}
  .summary-item span {{
    font-size: 20px;
    font-weight: 700;
    color: #1B365D;
    font-variant-numeric: tabular-nums;
  }}
  .ledger-table {{
    width: 100%;
    border-collapse: collapse;
    background: #FFFFFF;
    border: 1px solid #D4D4D4;
    margin-bottom: 22px;
    font-size: 14px;
  }}
  .ledger-table th {{
    background-color: #F3F1EC;
    color: #1B365D;
    font-family: "Times New Roman", Times, serif;
    font-weight: 700;
    text-align: left;
    padding: 9px 12px;
    border-bottom: 2px solid #1B365D;
    border-right: 1px solid #E5E5E5;
  }}
  .ledger-table td {{
    padding: 8px 12px;
    border-bottom: 1px solid #D4D4D4;
    border-right: 1px solid #EEEEEE;
  }}
  .ledger-table th.num,
  .ledger-table td.amount {{
    text-align: right;
    font-variant-numeric: tabular-nums;
  }}
  .credit {{ color: #14532D; }}
  .debit {{ color: #7F1D1D; }}
  .mono-id {{
    font-family: "Courier New", Courier, monospace;
    font-size: 13px;
  }}
  .status-pass {{
    color: #14532D;
    font-weight: 700;
    border: 1px solid #14532D;
    padding: 1px 6px;
  }}
  .status-warn {{
    color: #7C2D12;
    font-weight: 700;
    border: 1px solid #7C2D12;
    padding: 1px 6px;
  }}
  .status-fail {{
    color: #7F1D1D;
    font-weight: 700;
    border: 1px solid #7F1D1D;
    padding: 1px 6px;
  }}
  footer {{
    margin-top: 28px;
    border-top: 1px solid #D4D4D4;
    padding-top: 10px;
    font-size: 12px;
    color: #4A4A4A;
  }}
</style>
</head>
<body>
  <header>
    <h1>FinLedger360 &mdash; Daily Settlement &amp; ACID Ledger Reconciliation Statement</h1>
    <div class="meta">Batch Reference: <span class="mono-id">{BATCH_ID}</span> | Currency: INR | Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}</div>
  </header>

  <section class="summary-strip">
    <div class="summary-item"><strong>Staged Rows</strong><span>{stats['staged_total']}</span></div>
    <div class="summary-item"><strong>Settled Rows</strong><span>{stats['settled_total']}</span></div>
    <div class="summary-item"><strong>Quarantined (Dup/Orphan/Null)</strong><span>{stats['QUARANTINED_DUPLICATE'] + stats['QUARANTINED_ORPHAN'] + stats['QUARANTINED_NULL_OR_NEG']}</span></div>
    <div class="summary-item"><strong>High-Value Outliers (&gt;1,00,000)</strong><span>{stats['outlier_flagged']}</span></div>
  </section>

  <h2>1. Account-Level ACID Balance Reconciliation (<span class="mono-id">vw_account_reconciliation</span>)</h2>
  <table class="ledger-table">
    <thead>
      <tr>
        <th>Account ID</th>
        <th>Customer ID</th>
        <th>Type</th>
        <th class="num">Opening Bal</th>
        <th class="num">Total Credit</th>
        <th class="num">Total Debit</th>
        <th class="num">Closing Bal</th>
        <th class="num">Variance</th>
      </tr>
    </thead>
    <tbody>
{acct_trs}
    </tbody>
  </table>

  <h2>2. SQL Invariant Gate Results (<span class="mono-id">ledger_reconciliation.sql</span>)</h2>
  <table class="ledger-table">
    <thead>
      <tr>
        <th>Invariant Check</th>
        <th>Gate Status</th>
        <th class="num">Row Count</th>
        <th>Audit Observation</th>
      </tr>
    </thead>
    <tbody>
{check_trs}
    </tbody>
  </table>

  <h2>3. Fraud &amp; High-Value Spike Register (&gt; INR 1,00,000 or |Z| &gt; 3.0)</h2>
  <table class="ledger-table">
    <thead>
      <tr>
        <th>Transaction Ref</th>
        <th>Account ID</th>
        <th>Type</th>
        <th>Channel</th>
        <th class="num">Amount (INR)</th>
        <th class="num">Z-Score</th>
      </tr>
    </thead>
    <tbody>
{outlier_trs}
    </tbody>
  </table>

  <h2>4. Complete ETL Audit &amp; Quarantine Log (<span class="mono-id">etl_audit_log</span>)</h2>
  <table class="ledger-table">
    <thead>
      <tr>
        <th>Check / Quarantine Rule</th>
        <th>Status</th>
        <th class="num">Violations</th>
        <th>Details</th>
      </tr>
    </thead>
    <tbody>
{quarantine_trs}
    </tbody>
  </table>

  <footer>
    FinLedger360 Quality Engineering Architecture &mdash; ACID Formula: ABS(opening_bal + SUM(credit) - SUM(debit) - closing_bal) &lt;= 0.0001
  </footer>
</body>
</html>
"""
    REPORT_PATH.write_text(html_doc, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="FinLedger360 Settlement ETL & SQL Reconciliation")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="Path to SQLite ledger DB")
    args = parser.parse_args()

    if args.db.exists():
        args.db.unlink()

    conn = sqlite3.connect(args.db)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        seed_source_and_staging(conn)
        stats = run_settlement_etl(conn)
        checks, hard_failure = run_reconciliation_checks(conn)
        render_html_report(conn, stats, checks)

        print(f"[ETL] Batch={BATCH_ID} Staged={stats['staged_total']} Settled={stats['settled_total']} "
              f"Quarantined={stats['QUARANTINED_DUPLICATE'] + stats['QUARANTINED_ORPHAN'] + stats['QUARANTINED_NULL_OR_NEG']} "
              f"Outliers={stats['outlier_flagged']}")
        for c in checks:
            print(f"[SQL] {c['check_name']}: status={c['status']} count={c['count']}")
        print(f"[REPORT] Generated {REPORT_PATH}")
        return 1 if hard_failure else 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
