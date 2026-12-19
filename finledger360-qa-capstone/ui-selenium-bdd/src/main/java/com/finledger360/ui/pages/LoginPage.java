package com.finledger360.ui.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;

import java.time.Duration;

/**
 * Page Object for ParaBank Login and isolated test customer registration.
 */
public class LoginPage extends BasePage {

    private final By usernameInput = By.name("username");
    private final By passwordInput = By.name("password");
    private final By loginButton = By.cssSelector("input[value='Log In']");
    private final By welcomeHeading = By.cssSelector("#rightPanel h1.title");

    // Registration locators for deterministic isolated customer creation
    private final By firstNameInput = By.id("customer.firstName");
    private final By lastNameInput = By.id("customer.lastName");
    private final By streetInput = By.id("customer.address.street");
    private final By cityInput = By.id("customer.address.city");
    private final By stateInput = By.id("customer.address.state");
    private final By zipInput = By.id("customer.address.zipCode");
    private final By phoneInput = By.id("customer.phoneNumber");
    private final By ssnInput = By.id("customer.ssn");
    private final By regUsernameInput = By.id("customer.username");
    private final By regPasswordInput = By.id("customer.password");
    private final By repeatedPasswordInput = By.id("repeatedPassword");
    private final By registerSubmitBtn = By.cssSelector("input[value='Register']");

    public LoginPage(WebDriver driver) {
        super(driver);
    }

    public AccountsOverviewPage openAndLogin(String username, String password) {
        driver.get(baseUrl + "/index.htm");
        typeText(usernameInput, username);
        typeText(passwordInput, password);
        click(loginButton);
        logger.info("Logged in as {}", username);
        return new AccountsOverviewPage(driver);
    }

    public AccountsOverviewPage registerFreshCustomer(String username, String password){
        ensureParaBankJdbcMode();
        driver.get(baseUrl + "/register.htm");
        typeText(firstNameInput, "Fin");
        typeText(lastNameInput, "Ledger");
        typeText(streetInput, "100 Dalal Street");
        typeText(cityInput, "Mumbai");
        typeText(stateInput, "MH");
        typeText(zipInput, "400001");
        typeText(phoneInput, "9876543210");
        typeText(ssnInput, "123-45-6789");
        typeText(regUsernameInput, username);
        typeText(regPasswordInput, password);
        typeText(repeatedPasswordInput, password);
        click(registerSubmitBtn);
        //driver.manage().timeouts().implicitlyWait(Duration.ofSeconds(20));
        String title = waitVisible(welcomeHeading).getText().trim();
        logger.info("Registered fresh ParaBank user '{}' -> '{}'", username, title);
        return new AccountsOverviewPage(driver).open();
    }
}
