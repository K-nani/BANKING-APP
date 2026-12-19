package com.finledger360.ui.listeners;

import com.finledger360.ui.bdd.Hooks;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.TakesScreenshot;
import org.openqa.selenium.WebDriver;
import org.testng.ITestListener;
import org.testng.ITestResult;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.Instant;

/**
 * TestNG Listener capturing structured execution logs and failure screenshots.
 */
public class TestListener implements ITestListener {

    private static final Logger logger = LogManager.getLogger(TestListener.class);

    @Override
    public void onTestStart(ITestResult result) {
        logger.info("START TestNG test: {}.{}", result.getTestClass().getName(), result.getMethod().getMethodName());
    }

    @Override
    public void onTestSuccess(ITestResult result) {
        logger.info("PASS TestNG test: {}", result.getMethod().getMethodName());
    }

    @Override
    public void onTestFailure(ITestResult result) {
        logger.error("FAIL TestNG test: {} - {}", result.getMethod().getMethodName(),
                result.getThrowable() != null ? result.getThrowable().getMessage() : "Unknown error");
        try {
            WebDriver driver = Hooks.getDriver();
            if (driver instanceof TakesScreenshot ts) {
                byte[] png = ts.getScreenshotAs(OutputType.BYTES);
                Path dir = Paths.get("target", "screenshots");
                Files.createDirectories(dir);
                Path out = dir.resolve(result.getMethod().getMethodName() + "_" + Instant.now().toEpochMilli() + ".png");
                Files.write(out, png);
                logger.info("Saved failure screenshot to {}", out.toAbsolutePath());
            }
        } catch (IOException | RuntimeException ex) {
            logger.warn("Unable to capture failure screenshot: {}", ex.getMessage());
        }
    }
}
