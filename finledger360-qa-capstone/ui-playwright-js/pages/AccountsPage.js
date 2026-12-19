const { expect } = require('@playwright/test');

class AccountsPage {
  /**
   * @param {import('@playwright/test').Page} page
   */
  constructor(page) {
    this.page = page;
    this.overviewContainer = page.locator('#showOverview');
    this.accountLinks = page.locator('#accountTable tbody tr td a');
    this.accountRows = page.locator('#accountTable tbody tr');
  }

  async goto() {
    await this.page.goto('overview.htm');
    await expect(this.overviewContainer).toBeVisible();
    await expect(this.accountLinks.first()).toBeVisible();
  }

  async getAccountBalances() {
    await expect(this.accountLinks.first()).toBeVisible();
    const rowCount = await this.accountRows.count();
    const balances = {};
    for (let i = 0; i < rowCount; i++) {
      const row = this.accountRows.nth(i);
      const link = row.locator('td a');
      if ((await link.count()) > 0) {
        const acctId = (await link.first().innerText()).trim();
        const balText = (await row.locator('td').nth(1).innerText()).trim();
        balances[acctId] = Number(balText.replace(/[$,]/g, ''));
      }
    }
    return balances;
  }
}

module.exports = { AccountsPage };
