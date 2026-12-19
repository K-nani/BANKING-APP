
package com.finledger360.ui.bdd;

import io.cucumber.java.After;
import io.cucumber.java.Before;
import io.cucumber.java.Scenario;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.TakesScreenshot;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;

import java.time.Duration;
public class Hooks {

    private static final Logger logger = LogManager.getLogger(Hooks.class);
    private static final ThreadLocal<WebDriver> DRIVER_TL = new ThreadLocal<>();

    public static WebDriver getDriver() {
        return DRIVER_TL.get();
    }

    public static void initDriver() {

        if (DRIVER_TL.get() != null) {
            return;
        }

        String rawHeadless = System.getProperty("headless");
        boolean headless = rawHeadless != null
                && !rawHeadless.isBlank()
                && Boolean.parseBoolean(rawHeadless.trim());

        ChromeOptions options = new ChromeOptions();

        if (headless) {
            options.addArguments("--headless=new");
        }

        options.addArguments(
                "--window-size=1440,900",
                "--no-sandbox",
                "--disable-dev-shm-usage"
        );

        WebDriver driver = new ChromeDriver(options);

        driver.manage().timeouts().implicitlyWait(Duration.ZERO);
        driver.manage().timeouts().pageLoadTimeout(Duration.ofSeconds(30));

        DRIVER_TL.set(driver);

        logger.info("Initialized ChromeDriver via Hooks (headless={})", headless);
    }

    public static void quitDriver() {

        WebDriver driver = DRIVER_TL.get();

        if (driver != null) {
            try {
                driver.quit();
                logger.info("Closed ChromeDriver instance via Hooks");
            } finally {
                DRIVER_TL.remove();
            }
        }
    }

    @Before
    public void setUp(Scenario scenario) {
        logger.info(
                "Starting BDD scenario: {} tags={}",
                scenario.getName(),
                scenario.getSourceTagNames()
        );

        initDriver();
    }

    @After
    public void tearDown(Scenario scenario) {
        try {
            WebDriver driver = getDriver();

            if (scenario.isFailed() && driver instanceof TakesScreenshot ts) {
                byte[] screenshot = ts.getScreenshotAs(OutputType.BYTES);

                scenario.attach(
                        screenshot,
                        "image/png",
                        "failure-screenshot"
                );

                logger.error(
                        "Attached failure screenshot for scenario: {}",
                        scenario.getName()
                );
            }
        } finally {
            quitDriver();
        }
    }
}