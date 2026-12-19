# Banking App: Page Objects and Test Cases

This document describes the Page Object Model (POM) classes and automated test cases in the Banking App project.

## Page Object Model

The Selenium UI module keeps page interactions in `ui-selenium-bdd/src/main/java/com/finledger360/ui/pages/`.

| Page object | Responsibility |
|---|---|
| `BasePage` | Shared browser and page interaction methods |
| `LoginPage` | Login and customer registration |
| `AccountsOverviewPage` | Account overview, balances, and navigation |
| `OpenAccountPage` | Opening a new account |
| `TransferFundsPage` | Submitting fund transfers and reading confirmation |

The UI test and Cucumber step classes use these page objects instead of placing page interaction logic in the test cases.

## Test Cases

### Selenium UI tests

Located in `ui-selenium-bdd/src/test/`.

- **Cucumber scenarios:** `src/test/resources/features/banking_transfers.feature`, executed by `CucumberTestRunner`.
- **Data-driven transfer test:** `TestNgTransferTest` runs transfers of `40.00` and `75.25`. It registers a fresh customer, opens a savings account, transfers funds, checks the confirmation, and verifies both account balance changes.
- **Suite configuration:** `src/test/resources/testng.xml` runs the Cucumber runner and the TestNG data provider test.

Run from `ui-selenium-bdd/`:

```bash
mvn test