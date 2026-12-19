package com.finledger360.ui.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;

import java.math.BigDecimal;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Page Object for ParaBank Accounts Overview table (#accountTable).
 */
public class AccountsOverviewPage extends BasePage {

    private final By showOverviewContainer = By.id("showOverview");
    private final By accountRows = By.cssSelector("#accountTable tbody tr");
    private final By openNewAccountLink = By.linkText("Open New Account");
    private final By transferFundsLink = By.linkText("Transfer Funds");

    public AccountsOverviewPage(WebDriver driver) {
        super(driver);
    }

    public AccountsOverviewPage open() {
        driver.get(baseUrl + "/overview.htm");
        waitForAccountsTable();
        return this;
    }

    public AccountsOverviewPage waitForAccountsTable() {
        waitVisible(showOverviewContainer);
        wait.until(d -> d.findElements(accountRows).stream()
                .anyMatch(row -> !row.findElements(By.cssSelector("td a")).isEmpty()));
        return this;
    }

    public Map<String, BigDecimal> getAccountBalances() {
        waitForAccountsTable();
        Map<String, BigDecimal> balances = new LinkedHashMap<>();
        List<WebElement> rows = driver.findElements(accountRows);
        for (WebElement row : rows) {
            List<WebElement> linkCells = row.findElements(By.cssSelector("td a"));
            if (!linkCells.isEmpty()) {
                List<WebElement> cells = row.findElements(By.tagName("td"));
                String acctId = linkCells.get(0).getText().trim();
                String rawBalance = cells.get(1).getText().trim().replace("$", "").replace(",", "");
                balances.put(acctId, new BigDecimal(rawBalance));
            }
        }
        logger.info("Captured {} account balances: {}", balances.size(), balances);
        return balances;
    }

    public OpenAccountPage goToOpenAccount() {
        click(openNewAccountLink);
        return new OpenAccountPage(driver);
    }

    public TransferFundsPage goToTransferFunds() {
        click(transferFundsLink);
        return new TransferFundsPage(driver);
    }
}
