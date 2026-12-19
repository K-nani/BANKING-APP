package com.finledger360.ui.bdd;

import io.cucumber.testng.AbstractTestNGCucumberTests;
import io.cucumber.testng.CucumberOptions;

/**
 * Cucumber TestNG runner generating HTML & JSON reports for @smoke and @regression tags.
 */
@CucumberOptions(
        features = "src/test/resources/features",
        glue = {"com.finledger360.ui.bdd"},
        tags = "@smoke or @regression",
        plugin = {
                "pretty",
                "html:target/cucumber-reports/cucumber.html",
                "json:target/cucumber-reports/cucumber.json"
        },
        monochrome = true
)
public class CucumberTestRunner extends AbstractTestNGCucumberTests {
}
