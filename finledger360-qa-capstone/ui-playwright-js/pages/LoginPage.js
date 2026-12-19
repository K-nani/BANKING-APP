const { expect } = require('@playwright/test');

class LoginPage {
  /**
   * @param {import('@playwright/test').Page} page
   */
  constructor(page) {
    this.page = page;
    this.jdbcRadio = page.locator('#accessMode4');
    this.soapEndpointInput = page.locator('#soapEndpoint');
    this.restEndpointInput = page.locator('#restEndpoint');
    this.adminSubmitBtn = page.locator('#adminForm input[type="submit"]');
    this.adminSavedMsg = page.locator('#rightPanel b');

    this.firstNameInput = page.locator('[id="customer.firstName"]');
    this.lastNameInput = page.locator('[id="customer.lastName"]');
    this.streetInput = page.locator('[id="customer.address.street"]');
    this.cityInput = page.locator('[id="customer.address.city"]');
    this.stateInput = page.locator('[id="customer.address.state"]');
    this.zipInput = page.locator('[id="customer.address.zipCode"]');
    this.phoneInput = page.locator('[id="customer.phoneNumber"]');
    this.ssnInput = page.locator('[id="customer.ssn"]');
    this.regUsernameInput = page.locator('[id="customer.username"]');
    this.regPasswordInput = page.locator('[id="customer.password"]');
    this.repeatedPasswordInput = page.locator('#repeatedPassword');
    this.registerBtn = page.locator('input[value="Register"]');
    this.welcomeHeading = page.locator('#rightPanel h1.title');
  }

  async ensureJdbcMode() {
    await this.page.goto('admin.htm');
    if (!(await this.jdbcRadio.isChecked())) {
      await this.jdbcRadio.check();
      await this.soapEndpointInput.fill('');
      await this.restEndpointInput.fill('');
      await this.adminSubmitBtn.click();
      await expect(this.adminSavedMsg).toBeVisible();
    }
  }

  async registerFreshCustomer(username, password) {
    await this.ensureJdbcMode();
    await this.page.goto('register.htm');
    await this.firstNameInput.fill('Fin');
    await this.lastNameInput.fill('Ledger');
    await this.streetInput.fill('100 Dalal Street');
    await this.cityInput.fill('Mumbai');
    await this.stateInput.fill('MH');
    await this.zipInput.fill('400001');
    await this.phoneInput.fill('9876543210');
    await this.ssnInput.fill('123-45-6789');
    await this.regUsernameInput.fill(username);
    await this.regPasswordInput.fill(password);
    await this.repeatedPasswordInput.fill(password);
    await this.registerBtn.click();
    await expect(this.welcomeHeading).toContainText(`Welcome ${username}`);
  }
}

module.exports = { LoginPage };
