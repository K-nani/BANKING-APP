# Technical Requirements Document (TRD)
## FinLedger360 — System Architecture, Tooling & Integration Specifications

---

## 1. Verified Runtime & Toolchain Matrix
| Component | Technology / Version | Purpose |
|---|---|---|
| **Java Runtime & Build** | JDK `24.0.1`, Apache Maven `3.9.16` | Compiles and executes `ui-selenium-bdd` and `api-restassured` |
| **UI Automation (Java)** | Selenium `4.27.0`, TestNG `7.10.2`, Cucumber `7.20.1`, Log4j2 `2.24.3`, WebDriverManager `5.9.2` | POM + Gherkin BDD + parallel TestNG XML + custom Listeners |
| **API Automation (Java)** | REST Assured `5.5.0`, JsonPath, JSON Schema Validator, Jackson | CRUD chaining, schema assertions, negative status validation |
| **UI Automation (JS)** | Node.js `v22.20.0`, `@playwright/test` | POM, `{ request }` hybrid API/UI tests, Trace Viewer, failure videos |
| **DB & ETL Verification (Python)** | Python `3.13.14`, `pytest 9.2.0`, `sqlite3 3.50.4` | Fixture-driven SQLite reconciliation tests & settlement batch ETL |
| **Performance Engineering** | Apache JMeter `5.6.3` | Correlated HTTP samplers, CSV Data Set Config, Non-GUI HTML dashboard |
| **CI/CD Governance** | Jenkins Declarative Pipeline (`Jenkinsfile`) | Multi-stage Build, Test, Load/Stress, SQL Reconciliation, Artifact Archive |

---

## 2. Target Endpoints & Environment Configuration

### 2.1 ParaBank Banking Portal & REST API
- **Base URL**: `https://parabank.parasoft.com/parabank`
- **API Base URI**: `https://parabank.parasoft.com/parabank/services/bank`
- **Configurable Overrides**:
  - Java suites support `-DbaseUrl=...` / `-DapiBaseUrl=...` / `-Dheadless=true` / `-DofflineFallback=false`.
  - Playwright supports `PARABANK_BASE_URL` environment variable.
  - JMeter supports `-Jhost=parabank.parasoft.com -Jport=443 -Jprotocol=https -JbasePath=/parabank/services/bank`.

| Operation | Method & Path | Expected Status | Key Payload / Correlation |
|---|---|---|---|
| Authenticate / Customer Lookup | `GET /login/{username}/{password}` | `200` (valid), `400`/`401` (invalid) | Extracts `customer.id` |
| List Customer Accounts | `GET /customers/{customerId}/accounts` | `200` (valid), `400`/`404` (invalid) | Extracts `${accountId}` (`id`) |
| Account Details | `GET /accounts/{accountId}` | `200` (valid), `400`/`404` (not found) | Validates `id`, `customerId`, `type`, `balance` |
| Create Account | `POST /createAccount?customerId={id}&newAccountType={type}&fromAccountId={fromId}` | `200` | Returns newly created `account.id` |
| Fund Transfer | `POST /transfer?fromAccountId={from}&toAccountId={to}&amount={amt}` | `200` (valid), `400` (invalid) | Validates transfer confirmation |
| Bill Pay | `POST /billpay?accountId={from}&amount={amt}` | `200` | JSON payee payload |

> **Resilience Note**: Public demo servers (`parabank.parasoft.com`) periodically reset their HSQLDB state or return HTTP 5xx/timeouts under external load. Every suite implements explicit failure diagnostics and clean environment configuration so tests can target either the live ParaBank instance or a local/staging ParaBank mirror without altering test code.

---

## 3. Module-by-Module Technical Design

### 3.1 `ui-selenium-bdd/`
- **Pattern**: Page Object Model (`BasePage`, `LoginPage`, `AccountsOverviewPage`, `OpenAccountPage`, `TransferFundsPage`, `BillPayPage`).
- **Synchronization**: `WebDriverWait` (15s timeout) in `BasePage` (`waitVisible`, `waitClickable`, `selectByVisibleText`, `waitTextPresent`). Zero `Thread.sleep()`.
- **TestNG & BDD Integration**:
  - `testng.xml` orchestrates `TestNgTransferSuite` (with `@DataProvider` + `ITestListener` implementing screenshot/logging hooks) and `CucumberTestRunner` (`AbstractTestNGCucumberTests`).
  - `src/test/resources/features/banking_transfers.feature` uses `Scenario Outline` with `@smoke` and `@regression` tags.
  - `Hooks.java` initializes WebDriver per scenario (respecting `-Dheadless=true`), attaches failure screenshots to Cucumber reports, and quits cleanly.
  - `log4j2.xml` outputs structured logs to console and `target/logs/finledger-ui.log`.

### 3.2 `api-restassured/`
- **Pattern**: Reusable `RequestSpecification` (`BaseApiSpec`) with `Accept: application/json`, `Content-Type: application/json`, query/path params, and custom response logging.
- **Test Coverage**:
  - `AccountTransferApiTest.java`:
    - `GET /customers/{id}/accounts` with JSON Schema validation (`src/test/resources/schemas/accounts-schema.json`) and `JsonPath` extraction of `accountId` list.
    - CRUD Chaining: Create new Savings account (`newAccountType=1`) -> Verify new account appears in `/customers/{id}/accounts` -> Transfer funds -> Verify balance delta.
    - `@DataProvider` boundary & negative matrix (`400`, `401`/`403` auth guard check, `404` non-existent account/customer).

### 3.3 `ui-playwright-js/`
- **Configuration (`playwright.config.js`)**:
  - `trace: 'retain-on-failure'` (Trace Viewer `.zip` on failure, plus `--trace on` option for demos).
  - `video: 'retain-on-failure'` and `screenshot: 'only-on-failure'`.
  - Dedicated browser context per test; zero `page.waitForTimeout()`.
- **Architecture**:
  - `pages/`: `LoginPage.js`, `BillPayPage.js`, `AccountsPage.js`.
  - `tests/billpay.spec.js`: Positive Bill Pay POM workflow, negative insufficient-funds / invalid-account validation, and `{ request }` hybrid API-plus-UI verification test.

### 3.4 `py-pytest-suite/`
- **Fixtures (`conftest.py`)**:
  - Initializes an isolated temporary SQLite ledger database (`tmp_path / "test_ledger.db"`) loaded with the exact DDL from `DATABASE_SCHEMA.md` and deterministic seed accounts/transactions.
  - Provides `ledger_db` connection fixture and `post_transfer` helper simulating atomic debit/credit ledger posting.
- **Tests (`test_ledger_reconciliation.py`)**:
  - Markers: `@pytest.mark.smoke`, `@pytest.mark.regression`, `@pytest.mark.etl`.
  - `@pytest.mark.parametrize` verifying transaction persistence, ACID balance invariant, duplicate `txn_ref_id` rejection, orphan guard, and high-value (`> 100000`) outlier tagging.

### 3.5 `perf-jmeter/`
- **Test Plan (`finledger_stress.jmx`)**:
  - `CSV Data Set Config` reading `data.csv` (`username,password,transferAmount,payeeName`).
  - `HTTP Cookie Manager` + `HTTP Header Manager` (`Accept: application/json`).
  - **Thread Group 1 (`TG1_Load_15Users`)**: 15 threads, 15s ramp-up, 2 loops.
  - **Thread Group 2 (`TG2_Stress_StepUp_40Users`)**: 40 threads, 10s ramp-up, 2 loops.
  - **Correlation**: `JSONPostProcessor` / `RegexExtractor` extracts `${customerId}` from login and `${accountId}` / `${toAccountId}` from `/customers/${customerId}/accounts`, feeding `GET /accounts/${accountId}` and `POST /transfer`.
  - **Non-GUI Execution**: `jmeter -n -t finledger_stress.jmx -l results/results.jtl -e -o report/` (also supports local mock mode if target demo host throttles or is offline).

### 3.6 `etl-ledger-checks/`
- **Pipeline (`settlement_etl.py`)**:
  - Creates/connects `banking_ledger.db` using `schema.sql` (`dim_accounts`, `staging_txns`, `fact_ledger`, `etl_audit_log`).
  - Seeds realistic staging batch data (valid credits/debits, plus controllable test mode or clean batch mode; ensures clean target load rejects/quarantines malformed staging rows while logging anomalies, or fails strict gate if violations enter `fact_ledger`).
  - Computes per-transaction Z-score (`(x - mean) / std_dev`) and flags `> ₹1,00,000` (`100000.00`) or `|z| > 3.0` as `is_high_value_outlier = 1`.
  - Executes `ledger_reconciliation.sql` and renders `reconciliation_report.html` styled per `UI_UX.md` (`Times New Roman`, classic ivory/navy/crimson/forest-green palette).

---

## 4. Jenkins CI/CD Pipeline (`Jenkinsfile`)
5-stage pipeline:
1. **Checkout & Env Audit**: Print tool versions (`java`, `mvn`, `node`, `python`, `jmeter`).
2. **Java UI & API Tests**: Run `mvn test` in `api-restassured` and `ui-selenium-bdd` (headless).
3. **Playwright JS & PyTest Ledger Suite**: Run `npx playwright test` and `pytest -m smoke -v`.
4. **JMeter Performance & ETL SQL Gate**: Execute JMeter non-GUI CLI + `python settlement_etl.py --strict`.
5. **Archive Reports & Quality Gate**: Archive JUnit/TestNG XML, Cucumber HTML, Playwright HTML/Traces, JMeter HTML Dashboard, and `reconciliation_report.html`.
