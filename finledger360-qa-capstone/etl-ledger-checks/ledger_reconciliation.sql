-- FinLedger360 ACID & Data Quality Reconciliation Queries (TC-06 & TC-07)

-- 1. LEDGER_IMBALANCE: Fails if any account violates opening_bal + SUM(credit) - SUM(debit) == closing_bal
SELECT 'LEDGER_IMBALANCE' AS check_name,
       a.account_id,
       a.opening_bal,
       ROUND(COALESCE(SUM(CASE WHEN l.txn_type = 'CREDIT' AND l.status = 'POSTED' THEN l.txn_amount ELSE 0 END), 0), 2) AS total_credit,
       ROUND(COALESCE(SUM(CASE WHEN l.txn_type = 'DEBIT'  AND l.status = 'POSTED' THEN l.txn_amount ELSE 0 END), 0), 2) AS total_debit,
       a.closing_bal
FROM dim_accounts a
LEFT JOIN fact_ledger l ON a.account_id = l.account_id
GROUP BY a.account_id, a.opening_bal, a.closing_bal
HAVING ABS(a.opening_bal
       + COALESCE(SUM(CASE WHEN l.txn_type = 'CREDIT' AND l.status = 'POSTED' THEN l.txn_amount ELSE 0 END), 0)
       - COALESCE(SUM(CASE WHEN l.txn_type = 'DEBIT'  AND l.status = 'POSTED' THEN l.txn_amount ELSE 0 END), 0)
       - a.closing_bal) > 0.0001;

-- 2. DUPLICATE_TXN: Must return 0 rows
SELECT 'DUPLICATE_TXN' AS check_name, txn_ref_id, COUNT(*) AS occurrence_count
FROM fact_ledger
GROUP BY txn_ref_id
HAVING COUNT(*) > 1;

-- 3. ORPHAN_ACCOUNT: Must return 0 rows
SELECT 'ORPHAN_ACCOUNT' AS check_name, l.txn_ref_id, l.account_id
FROM fact_ledger l
LEFT JOIN dim_accounts a ON l.account_id = a.account_id
WHERE a.account_id IS NULL;

-- 4. NULL_OR_NEG_AMOUNT: Must return 0 rows
SELECT 'NULL_OR_NEG_AMOUNT' AS check_name, txn_ref_id, account_id, txn_amount
FROM fact_ledger
WHERE txn_amount IS NULL OR txn_amount <= 0;

-- 5. HIGH_VALUE_SPIKE: Flag transactions > INR 1,00,000 or |z_score| > 3.0
SELECT 'HIGH_VALUE_SPIKE' AS check_name, txn_ref_id, account_id, txn_amount, ROUND(z_score, 3) AS z_score
FROM fact_ledger
WHERE txn_amount > 100000 OR ABS(z_score) > 3.0;
