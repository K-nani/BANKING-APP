const { expect } = require('@playwright/test');

class BillPayPage {
  /**
   * @param {import('@playwright/test').Page} page
   */
  constructor(page) {
    this.page = page;
    this.payeeName = page.locator('input[name="payee.name"]');
    this.street = page.locator('input[name="payee.address.street"]');
    this.city = page.locator('input[name="payee.address.city"]');
    this.state = page.locator('input[name="payee.address.state"]');
    this.zipCode = page.locator('input[name="payee.address.zipCode"]');
    this.phone = page.locator('input[name="payee.phoneNumber"]');
    this.accountNumber = page.locator('input[name="payee.accountNumber"]');
    this.verifyAccount = page.locator('input[name="verifyAccount"]');
    this.amount = page.locator('input[name="amount"]');
    this.fromAccountSelect = page.locator('select[name="fromAccountId"]');
    this.sendPaymentBtn = page.locator('input[value="Send Payment"]');
    this.resultPanel = page.locator('#billpayResult');
    this.resultHeading = page.locator('#billpayResult h1.title');

    // Validation error locators
    this.mismatchError = page.locator('#validationModel-verifyAccount-mismatch');
    this.invalidAccountError = page.locator('#validationModel-account-invalid');
    this.emptyAmountError = page.locator('#validationModel-amount-empty');
    this.invalidAmountError = page.locator('#validationModel-amount-invalid');
  }

  async goto() {
    await this.page.goto('billpay.htm');
    await expect(this.payeeName).toBeVisible();
    await expect(this.fromAccountSelect.locator('option').first()).toBeAttached();
  }

  async fillAndSubmit(payee) {
    await this.payeeName.fill(payee.name);
    await this.street.fill(payee.street);
    await this.city.fill(payee.city);
    await this.state.fill(payee.state);
    await this.zipCode.fill(payee.zipCode);
    await this.phone.fill(payee.phone);
    await this.accountNumber.fill(payee.accountNumber);
    await this.verifyAccount.fill(payee.verifyAccount);
    await this.amount.fill(payee.amount);
    if (payee.fromAccountId) {
      await this.fromAccountSelect.selectOption(payee.fromAccountId);
    }
    await this.sendPaymentBtn.click();
  }
}

module.exports = { BillPayPage };
