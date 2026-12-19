const { test, expect } = require('@playwright/test');
const { LoginPage } = require('../pages/LoginPage');
const { AccountsPage } = require('../pages/AccountsPage');
const { BillPayPage } = require('../pages/BillPayPage');

function randomUser(prefix) {
  return `${prefix}_${Math.random().toString(36).substring(2, 10)}`;
}

test.describe('FinLedger360 Bill Payment & Hybrid API-UI Verification (TC-02)', () => {
  test('TC-02a: Positive Bill Pay POM workflow reconciles source balance', async ({ page }) => {
    const username = randomUser('finpw');
    const loginPage = new LoginPage(page);
    const accountsPage = new AccountsPage(page);
    const billPayPage = new BillPayPage(page);

    await loginPage.registerFreshCustomer(username, 'Demo@123');
    await accountsPage.goto();
    const beforeBalances = await accountsPage.getAccountBalances();
    const primaryAccountId = Object.keys(beforeBalances)[0];
    const openingBalance = beforeBalances[primaryAccountId];

    await billPayPage.goto();
    await billPayPage.fillAndSubmit({
      name: 'Tata Power Utility',
      street: '14 Ballard Estate',
      city: 'Mumbai',
      state: 'MH',
      zipCode: '400001',
      phone: '9820012345',
      accountNumber: '88776655',
      verifyAccount: '88776655',
      amount: '45.00',
      fromAccountId: primaryAccountId,
    });

    await expect(billPayPage.resultPanel).toBeVisible();
    await expect(billPayPage.resultHeading).toHaveText('Bill Payment Complete');

    await accountsPage.goto();
    const afterBalances = await accountsPage.getAccountBalances();
    expect(Number((openingBalance - afterBalances[primaryAccountId]).toFixed(2))).toBe(45.0);
  });

  test('TC-02b: Negative Bill Pay mismatched account, invalid amount & invalid API account', async ({ page, request }) => {
    const username = randomUser('finpwneg');
    const loginPage = new LoginPage(page);
    const billPayPage = new BillPayPage(page);

    await loginPage.registerFreshCustomer(username, 'Demo@123');
    await billPayPage.goto();

    // 1. Mismatched Verify Account & invalid non-numeric amount
    await billPayPage.fillAndSubmit({
      name: 'Invalid Utility',
      street: '10 Main St',
      city: 'Mumbai',
      state: 'MH',
      zipCode: '400001',
      phone: '9820000000',
      accountNumber: '123456',
      verifyAccount: '999999',
      amount: 'abc',
    });

    await expect(billPayPage.mismatchError).toBeVisible();
    await expect(billPayPage.mismatchError).toHaveText('The account numbers do not match.');
    await expect(billPayPage.invalidAmountError).toBeVisible();

    // 2. Empty amount & invalid non-numeric account number check
    await billPayPage.accountNumber.fill('invalid_acct');
    await billPayPage.verifyAccount.fill('invalid_acct');
    await billPayPage.amount.fill('');
    await billPayPage.sendPaymentBtn.click();
    await expect(billPayPage.invalidAccountError).toBeVisible();
    await expect(billPayPage.emptyAmountError).toBeVisible();

    // 3. Invalid account lookup via REST API check (400/404)
    const apiBase = 'https://parabank.parasoft.com/parabank/services/bank';
    const invalidAcctRes = await request.get(`${apiBase}/accounts/99999999`, {
      headers: { Accept: 'application/json' },
    });
    expect([400, 404]).toContain(invalidAcctRes.status());

    // 4. Negative Bill Pay API with invalid account rejects non-2xx (ParaBank returns 500 - logged as FIN-105)
    const invalidPayRes = await request.post(`${apiBase}/billpay?accountId=99999999&amount=100.00`, {
      headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
      data: {
        name: 'Bad Acct Utility',
        address: { street: '1 Main', city: 'Mumbai', state: 'MH', zipCode: '400001' },
        phoneNumber: '9820000000',
        accountNumber: 123456,
      },
    });
    expect(invalidPayRes.ok()).toBeFalsy();
  });

  test('TC-02c: Hybrid { request } API account balance matches Accounts Overview UI', async ({ page, request }) => {
    const username = randomUser('finpwhybrid');
    const password = 'Demo@123';
    const loginPage = new LoginPage(page);
    const accountsPage = new AccountsPage(page);

    await loginPage.registerFreshCustomer(username, password);

    const apiBase = 'https://parabank.parasoft.com/parabank/services/bank';
    const loginRes = await request.get(`${apiBase}/login/${username}/${password}`, {
      headers: { Accept: 'application/json' },
    });
    expect(loginRes.status()).toBe(200);
    const customer = await loginRes.json();

    const acctsRes = await request.get(`${apiBase}/customers/${customer.id}/accounts`, {
      headers: { Accept: 'application/json' },
    });
    expect(acctsRes.status()).toBe(200);
    const apiAccounts = await acctsRes.json();
    expect(apiAccounts.length).toBeGreaterThan(0);

    await accountsPage.goto();
    const uiBalances = await accountsPage.getAccountBalances();

    for (const acct of apiAccounts) {
      const idStr = String(acct.id);
      expect(uiBalances).toHaveProperty(idStr);
      expect(uiBalances[idStr]).toBeCloseTo(acct.balance, 2);
    }
  });
});
