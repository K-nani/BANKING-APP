Feature: FinLedger360 Banking Account Opening and Fund Transfer (TC-01)
  As a digital banking customer on ParaBank
  I want to open a new savings account and transfer funds between my accounts
  So that my debit and credit balances reconcile accurately

  Background:
    Given the customer has an active ParaBank banking session

  @smoke
  Scenario: Open a new Savings account from an existing Checking account
    When the customer opens a new "SAVINGS" account
    Then a newly generated account number should be displayed
    And the new account should appear in Accounts Overview

 @regression
 Scenario Outline: Transfer funds between accounts and verify updated balances
   Given the customer has a second "SAVINGS" account
   When the customer transfers "<amount>" from the primary account to the savings account
   Then the transfer confirmation "Transfer Complete!" should be displayed
   And the source and destination account balances should reflect "<amount>"

#    Examples:
#      | amount |
#      | 15.00  |
#      | 25.50  |
