# Application & Quality Engineering Flow (`APP_FLOW.md`)
## FinLedger360 — End-to-End Banking, API, ETL & CI/CD Flows

---

## 1. End-to-End Banking Transaction & Reconciliation Lifecycle

```mermaid
flowchart LR
    U[Customer / QA Harness] --> UI[ParaBank Web UI<br/>Selenium BDD & Playwright JS]
    U --> API[ParaBank REST API<br/>REST Assured & JMeter]
    UI --> TX[Core Banking Txn<br/>Open Account / Transfer / Bill Pay]
    API --> TX
    TX --> STG[(staging_txns<br/>Raw Settlement Feed)]
    STG --> ETL[settlement_etl.py<br/>Cleanse + Dedupe + Z-Score]
    ETL -->|Valid & Reconciled| FACT[(fact_ledger<br/>ACID Target Table)]
    ETL -->|Anomalies / Outliers| AUD[(etl_audit_log<br/>High-Value > INR 1,00,000)]
    FACT --> SQL[ledger_reconciliation.sql<br/>Balance / Dup / Orphan / Null Checks]
    DIM[(dim_accounts<br/>Master Account Balances)] --> SQL
    SQL --> RPT[reconciliation_report.html<br/>Classic Editorial Ledger Report]
```

---

## 2. API & JMeter Correlation Flow (`TC-03` & `TC-05`)

```mermaid
sequenceDiagram
    autonumber
    participant Client as REST Assured / JMeter
    participant Auth as /login/{user}/{pass}
    participant Accts as /customers/{customerId}/accounts
    participant Detail as /accounts/{accountId}
    participant Xfer as /transfer

    Client->>Auth: GET credentials
    Auth-->>Client: 200 OK (customer.id -> ${customerId})
    Client->>Accts: GET accounts for ${customerId}
    Accts-->>Client: 200 OK (accounts[0].id -> ${accountId}, accounts[1].id -> ${toAccountId})
    Client->>Detail: GET /accounts/${accountId}
    Detail-->>Client: 200 OK (verify opening balance & type)
    Client->>Xfer: POST fromAccountId=${accountId}&toAccountId=${toAccountId}&amount=${transferAmount}
    Xfer-->>Client: 200 OK (transfer confirmation)
    Client->>Detail: GET /accounts/${accountId}
    Detail-->>Client: 200 OK (closing balance == opening - amount)
```

---

## 3. Settlement ETL & ACID Gate Decision Flow (`TC-06` & `TC-07`)

```mermaid
flowchart TD
    S[Read staging_txns by batch_id] --> N{txn_amount IS NULL<br/>or <= 0?}
    N -->|Yes| Q1[Quarantine Row + Log NULL_OR_NEG_AMOUNT]
    N -->|No| D{Duplicate txn_ref_id<br/>in batch or fact_ledger?}
    D -->|Yes| Q2[Quarantine Duplicate + Log DUPLICATE_TXN]
    D -->|No| O{account_id exists in<br/>dim_accounts?}
    O -->|No| Q3[Quarantine Orphan + Log ORPHAN_ACCOUNT]
    O -->|Yes| Z[Compute Batch Mean, StdDev & Z-Score]
    Z --> F{txn_amount > 100000<br/>OR abs z_score > 3.0?}
    F -->|Yes| FLG[Insert into fact_ledger<br/>is_high_value_outlier = 1 + Log WARN]
    F -->|No| INS[Insert into fact_ledger<br/>is_high_value_outlier = 0]
    FLG --> UPD[Update dim_accounts.closing_bal]
    INS --> UPD
    UPD --> REC[Run ledger_reconciliation.sql]
    REC --> GATE{Any variance > 0.0001<br/>or dup/orphan > 0?}
    GATE -->|Yes| FAIL[Exit Non-Zero & Fail CI Gate]
    GATE -->|No| PASS[Emit reconciliation_report.html & Exit 0]
```

---

## 4. Jenkins CI/CD Pipeline Flow

```mermaid
flowchart LR
    P1[Stage 1: Env & Toolchain Check] --> P2[Stage 2: Java Maven Suites<br/>REST Assured + Selenium BDD]
    P2 --> P3[Stage 3: JS & Python Suites<br/>Playwright + PyTest Smoke]
    P3 --> P4[Stage 4: JMeter Stress + ETL SQL<br/>Non-GUI Dashboard + ACID Gate]
    P4 --> P5[Stage 5: Archive Reports<br/>TestNG / Cucumber / Playwright / JMeter / Ledger HTML]
```
