package com.finledger360.ui.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.Select;

/**
 * Page Object for ParaBank Transfer Funds (/transfer.htm).
 */
public class TransferFundsPage extends BasePage {

    private final By showForm = By.id("showForm");
    private final By amountInput = By.id("amount");
    private final By fromAccountSelect = By.id("fromAccountId");
    private final By toAccountSelect = By.id("toAccountId");
    private final By transferButton = By.cssSelector("#transferForm input[type='submit']");
    private final By resultContainer = By.id("showResult");
    private final By resultTitle = By.cssSelector("#showResult h1.title");

    public TransferFundsPage(WebDriver driver) {
        super(driver);
    }

    public TransferFundsPage submitTransfer(String amount, String fromAcct, String toAcct) {
        waitVisible(showForm);
        waitForSelectOptions(fromAccountSelect);
        waitForSelectOptions(toAccountSelect);
        typeText(amountInput, amount);
        new Select(waitClickable(fromAccountSelect)).selectByVisibleText(fromAcct);
        new Select(waitClickable(toAccountSelect)).selectByVisibleText(toAcct);
        waitVisible(showForm);
        click(transferButton);
        waitVisible(resultContainer);
        logger.info("Submitted transfer of {} from {} to {}", amount, fromAcct, toAcct);
        return this;
    }

    public String getConfirmationTitle() {
        return waitVisible(resultTitle).getText().trim();
    }
}
