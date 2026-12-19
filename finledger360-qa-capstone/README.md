# FinLedger360 – Digital Banking, Ledger Reconciliation & Fraud ETL Validator

**Project ID:** PRD-QA-02  
**Project Type:** BFSI Quality Engineering Capstone  
**Domain:** Banking, Financial Services & Insurance (BFSI)

---

## 1. Project Overview

FinLedger360 is an end-to-end Banking Quality Engineering and Test Automation project designed to validate critical digital banking operations, financial transactions, ledger reconciliation, settlement processing, and fraud detection workflows.

The project implements a multi-layer testing strategy covering UI automation, API testing, database validation, performance engineering, ETL validation, and CI/CD integration.

It combines industry-relevant automation frameworks and testing technologies to simulate real-world banking scenarios and identify functional defects, transaction inconsistencies, performance bottlenecks, and data integrity issues.

### Business Objective

To ensure that digital banking transactions are:

- Functionally correct and reliable.
- Secure against unauthorized access.
- Consistent across APIs, databases, and financial ledgers.
- Resilient under concurrent user activity.
- Properly reconciled during settlement processing.
- Monitored for suspicious financial transaction patterns.

---

## 2. Technology Stack

| Testing Layer | Technologies |
|---|---|
| UI Automation | Java, Selenium WebDriver, Cucumber BDD, TestNG |
| UI Automation (Modern) | JavaScript, Playwright |
| API Automation | Java, REST Assured |
| Database Testing | Python, PyTest, SQLite |
| Performance Testing | Apache JMeter |
| ETL Validation | Python |
| SQL Validation | SQL, ACID transaction checks |
| Build Management | Maven, npm |
| CI/CD | Jenkins |
| Reporting | HTML Reports, JMeter Dashboard, Playwright Trace Viewer |

---

## 3. System Architecture

The project follows a layered testing architecture to validate banking workflows across multiple application components.

```text
                  FINLEDGER360
                       |
             Digital Banking System
                       |
        +--------------+--------------+
        |              |              |
      UI Layer      API Layer      Database
        |              |              |
   +----+----+     REST Assured    PyTest
   |         |          |          SQLite
Selenium  Playwright    |              |
   |         |          |              |
   +----+----+----------+--------------+
                       |
               Settlement ETL
                       |
                Ledger SQL
                       |
              Reconciliation
                       |
               Fraud Validation
                       |
                JMeter Testing
                       |
                 Jenkins CI/CD
                       |
                Test Reports
```

---

## 4. Repository Structure

```text
finledger360-qa-capstone/
│
├── .gitignore
├── README.md
├── PRD.md
├── TRD.md
├── DATABASE_SCHEMA.md
├── APP_FLOW.md
├── UI_UX.md
├── TEST_PLAN.md
├── BUG_REPORTS.md
├── AI_USAGE_LOG.md
│
├── Jenkinsfile
│
├── ui-selenium-bdd/
│   └── Java Selenium POM + Cucumber BDD
│
├── ui-playwright-js/
│   └── Playwright POM + Trace Viewer + Failure Videos
│
├── api-restassured/
│   └── REST Assured API Automation Suite
│
├── py-pytest-suite/
│   └── Python PyTest Database Reconciliation
│
├── perf-jmeter/
│   └── JMeter Load & Stress Testing
│
└── etl-ledger-checks/
    ├── settlement_etl.py
    ├── ledger_reconciliation.sql
    └── HTML Reports
```

---

## 5. Core Testing Scenarios

| Test ID | Module | Scenario | Validation |
|---|---|---|---|
| TC-01 | Selenium BDD | Digital banking UI workflows | POM, Cucumber scenarios |
| TC-02 | Playwright | UI and hybrid API testing | Trace, video, APIRequestContext |
| TC-03 | REST Assured | Account and fund transfer APIs | Status codes, JSON Schema, JsonPath |
| TC-04 | PyTest | Database reconciliation | SQLite balance and transaction validation |
| TC-05 | JMeter | Load and stress testing | 15-user load, 40-user stress |
| TC-06 | ETL & SQL | Settlement and ledger validation | ACID, duplicates, orphan records, NULL and 3-sigma checks |
| TC-07 | Fraud Detection & CI/CD | Suspicious transaction detection | ₹1,00,000 threshold, audit and Jenkins pipeline |

---

## 6. Panel Evaluation & Rubric Mapping

| Evaluation Criterion | Weight | Covered Modules |
|---|---:|---|
| Test Planning, Agile & Defect Management | 15% | PRD, TEST_PLAN, BUG_REPORTS |
| UI Automation | 25% | Selenium BDD, Playwright |
| API Automation | 20% | REST Assured |
| Performance, ETL & SQL | 20% | JMeter, PyTest, SQL |
| Jenkins CI/CD, AI Audit & Demonstration | 20% | Jenkinsfile, AI_USAGE_LOG |

**Total: 100%**

---

## 7. Prerequisites & Environment Setup

Install the following tools before executing the project:

- Java JDK (compatible with the Maven project configuration).
- Apache Maven.
- Node.js and npm.
- Python 3.
- Apache JMeter.
- Jenkins (for CI/CD execution).
- Google Chrome or another supported browser.
- Git.

Verify installations:

```bash
java -version
mvn -version
node -version
npm -version
python --version
jmeter --version
```

---

