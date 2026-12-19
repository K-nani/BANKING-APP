package com.finledger360.ui.tests;

import com.finledger360.ui.bdd.Hooks;
import com.finledger360.ui.pages.AccountsOverviewPage;
import com.finledger360.ui.pages.LoginPage;
import com.finledger360.ui.pages.OpenAccountPage;
import com.finledger360.ui.pages.TransferFundsPage;
import org.testng.Assert;
import org.testng.annotations.AfterMethod;
import org.testng.annotations.BeforeMethod;
import org.testng.annotations.DataProvider;
import org.testng.annotations.Test;

import java.math.BigDecimal;
import java.util.Map;
import java.util.UUID;

/**
 * TestNG @DataProvider verification of ParaBank fund transfers (zero hard sleeps).
 */
public class TestNgTransferTest {

    @BeforeMethod(alwaysRun = true)
    public void init() {
        Hooks.initDriver();
    }

    @AfterMethod(alwaysRun = true)
    public void cleanup() {
        Hooks.quitDriver();
    }

    @DataProvider(name = "transferAmounts")
    public Object[][] transferAmounts() {
        return new Object[][]{
                {"40.00"},
                {"75.25"}
        };
    }

    @Test(dataProvider = "transferAmounts", description = "Verify TestNG DataProvider transfer and balance reconciliation")
    public void testTransferFundsWithDataProvider(String amount) {
        String user = "finng_" + UUID.randomUUID().toString().substring(0, 8);
        AccountsOverviewPage overview = new LoginPage(Hooks.getDriver())
                .registerFreshCustomer(user, "Demo@123");

        String primaryId = overview.getAccountBalances().keySet().iterator().next();
        OpenAccountPage openPage = overview.goToOpenAccount();
        String savingsId = openPage.openNewAccount("SAVINGS");

        Map<String, BigDecimal> before = overview.open().getAccountBalances();
        TransferFundsPage transferPage = overview.goToTransferFunds();
        transferPage.submitTransfer(amount, primaryId, savingsId);
        Assert.assertEquals(transferPage.getConfirmationTitle(), "Transfer Complete!");

        Map<String, BigDecimal> after = overview.open().getAccountBalances();
        BigDecimal expectedDelta = new BigDecimal(amount);
        Assert.assertEquals(before.get(primaryId).subtract(after.get(primaryId)).compareTo(expectedDelta), 0);
        Assert.assertEquals(after.get(savingsId).subtract(before.get(savingsId)).compareTo(expectedDelta), 0);
    }
}
