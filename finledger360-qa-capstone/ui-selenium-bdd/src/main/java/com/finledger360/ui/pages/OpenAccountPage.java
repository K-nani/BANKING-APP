package com.finledger360.ui.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;

/**
 * Page Object for ParaBank Open New Account (/openaccount.htm).
 */
public class OpenAccountPage extends BasePage {

    private final By accountTypeSelect = By.id("type");
    private final By fromAccountSelect = By.id("fromAccountId");
    private final By openAccountButton = By.cssSelector("input[value='Open New Account']");
    private final By resultPanel = By.id("openAccountResult");
    private final By resultHeading = By.cssSelector("#openAccountResult h1.title");
    private final By newAccountIdLink = By.id("newAccountId");

    public OpenAccountPage(WebDriver driver) {
        super(driver);
    }

    public String openNewAccount(String accountType) {
        waitForSelectOptions(accountTypeSelect);
        selectByVisibleText(accountTypeSelect, accountType);
        waitForSelectOptions(fromAccountSelect);
        click(openAccountButton);

        waitVisible(resultPanel);
        wait.until(d -> !d.findElement(newAccountIdLink).getText().trim().isEmpty());
        String newId = driver.findElement(newAccountIdLink).getText().trim();
        logger.info("Opened new {} account id={} ({})", accountType, newId, driver.findElement(resultHeading).getText().trim());
        return newId;
    }
}
