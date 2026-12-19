# FinLedger360 — Digital Banking, Ledger Reconciliation & Fraud ETL Validator (`PRD-QA-02`)

An end-to-end **BFSI Quality Engineering Capstone** validating digital banking workflows across **UI (Selenium BDD + Playwright JS)**, **API (REST Assured)**, **DB Reconciliation (Python-PyTest)**, **Performance/Stress Engineering (Apache JMeter)**, **Settlement ETL & ACID SQL**, and **Jenkins CI/CD Governance**.

---

## Architecture & Repository Layout

```text
finledger360-qa-capstone/
├── .gitignore
├── README.md                     # Architecture, setup, CLI commands, rubric mapping
├── PRD.md                        # Product Requirements Document (BFSI problem, invariants, NFRs)
├── TRD.md                        # Technical Requirements Document (stack, API/ETL/JMeter/CI specs)
├── DATABASE_SCHEMA.md            # ER diagram (Mermaid), DDL, dim_accounts, staging_txns, fact_ledger
├── APP_FLOW.md                   # End-to-end banking, API, ETL & CI/CD flowcharts (Mermaid)
├── UI_UX.md                      # Classic banking UI/UX spec (Times New Roman, anti-AI-slop tokens)
├── TEST_PLAN.md                  # 1-page Test Plan with 18 scenarios (P0/P1/P2)
├── BUG_REPORTS.md                # 7-field Jira-style BFSI severity/priority bug tickets
├── AI_USAGE_LOG.md               # AI SQL review, boundary test data & anomaly detection notes
├── Jenkinsfile                   # CI/CD Build -> Test -> JMeter -> SQL -> Archive Reports
├── ui-selenium-bdd/              # Java Selenium POM + Cucumber Scenario Outline + Log4j2
├── ui-playwright-js/             # Playwright POM + Trace Viewer + Failure Videos + { request }
├── api-restassured/              # Account & Transfer API suite + Schema/JsonPath + Negative 4xx
├── py-pytest-suite/              # Python-PyTest + SQLite DB fixture reconciliation
├── perf-jmeter/                  # Correlated banking .jmx + CSV + Non-GUI HTML dashboard
└── etl-ledger-checks/            # settlement_etl.py + ledger_reconciliation.sql + HTML report
```

---

## Core Scenarios & Panel Rubric Coverage

| Rubric Criterion (Weight) | Capstone Module(s) | Core Scenarios Covered |
|---|---|---|
| **Test Plan, Agile & Bug Reports (15%)** | `TEST_PLAN.md`, `BUG_REPORTS.md`, `PRD.md` | 18 prioritized scenarios (P0/P1/P2), 7-field Jira-style BFSI defect log |
| **UI Automation (25%)** | `ui-selenium-bdd/`, `ui-playwright-js/`, `py-pytest-suite/` | **TC-01** (Selenium POM + Cucumber BDD), **TC-02** (Playwright POM + Trace/Video + `{ request }`), **TC-04** (PyTest SQLite reconciliation) |
| **API Automation (20%)** | `api-restassured/` | **TC-03** (`GET /customers/{id}/accounts`, `POST /transfer`, JSON Schema/JsonPath, CRUD chaining, `400`/`401`/`403`/`404`) |
| **JMeter Performance & ETL/SQL (20%)** | `perf-jmeter/`, `etl-ledger-checks/` | **TC-05** (15-user Load + 40-user Stress step-up, `${accountId}` correlation, HTML report), **TC-06** (ACID balance, duplicate, orphan, null/3-sigma checks) |
| **Jenkins CI/CD, AI Audit & Demo (20%)** | `Jenkinsfile`, `AI_USAGE_LOG.md` | **TC-07** (`> ₹1,00,000` spike detection, boundary test data, human code-review sign-off, 5-stage Jenkins pipeline) |

---

## Quickstart CLI Commands

```powershell
# 1. Java API Automation (REST Assured)
cd api-restassured
mvn test

# 2. Java UI Automation (Selenium + TestNG + Cucumber BDD)
cd ..\ui-selenium-bdd
mvn test                     # Opens Chrome browser (headed by default)
# mvn test -Dheadless=true   # Headless mode for CI/CD

# 3. Playwright JS UI + Hybrid API Suite
cd ..\ui-playwright-js
npm install
npx playwright test

# 4. Python PyTest Ledger Reconciliation Suite
cd ..\py-pytest-suite
python -m pytest -m smoke -v

# 5. Settlement ETL & ACID SQL Reconciliation
cd ..\etl-ledger-checks
python settlement_etl.py

# 6. Apache JMeter Non-GUI Performance & Stress Run
cd ..\perf-jmeter
jmeter -n -t finledger_stress.jmx -l results\results.jtl -e -o report
```
