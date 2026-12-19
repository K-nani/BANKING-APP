package com.finledger360.ui.pages;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.Select;
import org.openqa.selenium.support.ui.WebDriverWait;

import java.time.Duration;
import java.util.List;

/**
 * Base Page Object providing explicit WebDriverWait utilities (zero hard sleeps).
 */
public abstract class BasePage {

    protected final WebDriver driver;
    protected final WebDriverWait wait;
    protected final Logger logger = LogManager.getLogger(getClass());
    protected final String baseUrl;

    protected BasePage(WebDriver driver) {
        this.driver = driver;
        this.wait = new WebDriverWait(driver, Duration.ofSeconds(20));
        String rawBaseUrl = System.getProperty("baseUrl");
        this.baseUrl = (rawBaseUrl == null || rawBaseUrl.isBlank())
                ? "https://parabank.parasoft.com/parabank"
                : rawBaseUrl.trim();
    }

    protected WebElement waitVisible(By locator) {
        return wait.until(ExpectedConditions.visibilityOfElementLocated(locator));
    }

    protected WebElement waitClickable(By locator) {
        return wait.until(ExpectedConditions.elementToBeClickable(locator));
    }

    protected void typeText(By locator, String value) {
        WebElement el = waitVisible(locator);
        el.clear();
        el.sendKeys(value);
    }

    protected void click(By locator) {
        waitClickable(locator).click();
    }

    protected void waitForSelectOptions(By selectLocator) {
        wait.until(d -> {
            List<WebElement> opts = d.findElements(selectLocator);
            if (opts.isEmpty()) {
                return false;
            }
            Select sel = new Select(opts.get(0));
            return !sel.getOptions().isEmpty()
                    && !sel.getFirstSelectedOption().getText().trim().isEmpty();
        });
    }

    protected void selectByVisibleText(By selectLocator, String text) {
        waitForSelectOptions(selectLocator);
        new Select(waitClickable(selectLocator)).selectByVisibleText(text);
    }

    /**
     * Ensures ParaBank public demo server is configured in default JDBC data access mode.
     */
    public void ensureParaBankJdbcMode() {
        driver.get(baseUrl + "/admin.htm");
        By jdbcRadio = By.id("accessMode4");
        WebElement radio = waitVisible(jdbcRadio);
        if (!radio.isSelected()) {
            radio.click();
            typeText(By.id("soapEndpoint"), "");
            typeText(By.id("restEndpoint"), "");
            click(By.cssSelector("#adminForm input[type='submit']"));
            waitVisible(By.cssSelector("#rightPanel b"));
            logger.info("Restored ParaBank Data Access Mode to JDBC");
        }
    }
}
