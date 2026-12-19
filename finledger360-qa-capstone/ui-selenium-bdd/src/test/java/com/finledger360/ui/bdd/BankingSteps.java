package com.finledger360.ui.bdd;

import com.finledger360.ui.pages.AccountsOverviewPage;
import com.finledger360.ui.pages.LoginPage;
import com.finledger360.ui.pages.OpenAccountPage;
import com.finledger360.ui.pages.TransferFundsPage;
import io.cucumber.java.en.And;
import io.cucumber.java.en.Given;
import io.cucumber.java.en.Then;
import io.cucumber.java.en.When;
import org.testng.Assert;

import java.math.BigDecimal;
import java.util.Map;
import java.util.UUID;

/**
 * Cucumber step definitions for FinLedger360 banking UI flows (TC-01).
 */
public class BankingSteps {

    private AccountsOverviewPage overviewPage;
    private TransferFundsPage transferPage;
    private String primaryAccountId;
    private String savingsAccountId;
    private BigDecimal beforePrimaryBal;
    private BigDecimal beforeSavingsBal;

    @Given("the customer has an active ParaBank banking session")
    public void customerHasActiveSession() {
        String uniqueUser = "finbdd_" + UUID.randomUUID().toString().substring(0, 8);
        LoginPage loginPage = new LoginPage(Hooks.getDriver());
        overviewPage = loginPage.registerFreshCustomer(uniqueUser, "Demo@123");
        Map<String, BigDecimal> balances = overviewPage.getAccountBalances();
        Assert.assertFalse(balances.isEmpty(), "Expected initial Checking account after registration");
        primaryAccountId = balances.keySet().iterator().next();
    }

    @When("the customer opens a new {string} account")
    public void customerOpensNewAccount(String accountType) {
        OpenAccountPage openPage = overviewPage.goToOpenAccount();
        savingsAccountId = openPage.openNewAccount(accountType);
    }

    @Then("a newly generated account number should be displayed")
    public void verifyGeneratedAccountNumber() {
        Assert.assertNotNull(savingsAccountId);
        Assert.assertTrue(savingsAccountId.matches("\\d+"), "Expected numeric account ID, got: " + savingsAccountId);
    }

    @And( "the new account should appear in Accounts Overview")
    public void verifyNewAccountInOverview() {
        overviewPage = overviewPage.open();
        Map<String, BigDecimal> balances = overviewPage.getAccountBalances();
        Assert.assertTrue(balances.containsKey(savingsAccountId),
                "New account " + savingsAccountId + " missing from Accounts Overview: " + balances.keySet());
    }

    @Given("the customer has a second {string} account")
    public void customerHasSecondAccount(String accountType) {
        OpenAccountPage openPage = overviewPage.goToOpenAccount();
        savingsAccountId = openPage.openNewAccount(accountType);
        overviewPage = overviewPage.open();
        Map<String, BigDecimal> balances = overviewPage.getAccountBalances();
        beforePrimaryBal = balances.get(primaryAccountId);
        beforeSavingsBal = balances.get(savingsAccountId);
        Assert.assertNotNull(beforePrimaryBal);
        Assert.assertNotNull(beforeSavingsBal);
    }

    @When("the customer transfers {string} from the primary account to the savings account")
    public void customerTransfersBetweenAccounts(String amount) {
        transferPage = overviewPage.goToTransferFunds();
        transferPage.submitTransfer(amount, primaryAccountId, savingsAccountId);
    }

    @Then("the transfer confirmation {string} should be displayed")
    public void verifyTransferConfirmation(String expectedTitle) {
        Assert.assertEquals(transferPage.getConfirmationTitle(), expectedTitle);
    }

    @And("the source and destination account balances should reflect {string}")
    public void verifyUpdatedBalances(String amountStr) {
        BigDecimal delta = new BigDecimal(amountStr);
        overviewPage = overviewPage.open();
        Map<String, BigDecimal> afterBalances = overviewPage.getAccountBalances();

        BigDecimal afterPrimaryBal = afterBalances.get(primaryAccountId);
        BigDecimal afterSavingsBal = afterBalances.get(savingsAccountId);

        Assert.assertEquals(
                beforePrimaryBal.subtract(afterPrimaryBal).compareTo(delta),
                0,
                "Source account debit mismatch: before=" + beforePrimaryBal + ", after=" + afterPrimaryBal
        );
        Assert.assertEquals(
                afterSavingsBal.subtract(beforeSavingsBal).compareTo(delta),
                0,
                "Destination account credit mismatch: before=" + beforeSavingsBal + ", after=" + afterSavingsBal
        );
    }
}
