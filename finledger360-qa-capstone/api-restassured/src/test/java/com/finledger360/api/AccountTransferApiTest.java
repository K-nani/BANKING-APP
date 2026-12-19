package com.finledger360.api;

import io.restassured.module.jsv.JsonSchemaValidator;
import io.restassured.path.json.JsonPath;
import io.restassured.response.Response;
import org.testng.Assert;
import org.testng.annotations.DataProvider;
import org.testng.annotations.Test;

import java.math.BigDecimal;
import java.util.List;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.anyOf;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.greaterThan;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.notNullValue;

/**
 * TC-03: Account & Transfer REST Assured suite covering Schema/JsonPath validation,
 * CRUD chaining, and negative 400/401/403/404 status assertions.
 */
public class AccountTransferApiTest extends BaseApiTest {

    @Test(priority = 1, description = "TC-03a: Validate GET /customers/{id}/accounts JSON Schema & JsonPath extraction")
    public void testGetCustomerAccountsSchemaAndJsonPath() {
        Response response = given()
                .spec(apiSpec)
                .pathParam("customerId", customerId)
                .when()
                .get("/customers/{customerId}/accounts")
                .then()
                .statusCode(200)
                .body(JsonSchemaValidator.matchesJsonSchemaInClasspath("schemas/accounts-schema.json"))
                .body("size()", greaterThan(0))
                .extract()
                .response();

        JsonPath jp = response.jsonPath();
        List<Integer> accountIds = jp.getList("id");
        List<String> accountTypes = jp.getList("type");

        Assert.assertFalse(accountIds.isEmpty(), "Expected at least one account for customer " + customerId);
        Assert.assertTrue(
                accountTypes.stream().allMatch(t -> t.equals("CHECKING") || t.equals("SAVINGS") || t.equals("LOAN")),
                "Unexpected account type in response: " + accountTypes
        );
        logger.info("Verified schema and JsonPath for {} accounts: {}", accountIds.size(), accountIds);
    }

    @Test(priority = 2, description = "TC-03b: CRUD chaining Create Account -> Get Account -> Transfer -> Verify Balance Delta")
    public void testCrudChainingCreateAccountTransferAndVerifyBalance() {
        // 1. Create a new SAVINGS account (newAccountType=1) funded from primaryAccountId
        Response createResponse = given()
                .spec(apiSpec)
                .queryParam("customerId", customerId)
                .queryParam("newAccountType", 1)
                .queryParam("fromAccountId", primaryAccountId)
                .when()
                .post("/createAccount")
                .then()
                .statusCode(200)
                .body("id", notNullValue())
                .body("customerId", equalTo(customerId))
                .body("type", equalTo("SAVINGS"))
                .extract()
                .response();

        int newSavingsId = createResponse.jsonPath().getInt("id");
        logger.info("Created new SAVINGS account id={} from source={}", newSavingsId, primaryAccountId);

        // 2. Read newly created account opening balance
        BigDecimal beforeBalance = new BigDecimal(
                given()
                        .spec(apiSpec)
                        .pathParam("accountId", newSavingsId)
                        .when()
                        .get("/accounts/{accountId}")
                        .then()
                        .statusCode(200)
                        .body("id", equalTo(newSavingsId))
                        .extract()
                        .jsonPath()
                        .getString("balance")
        );

        // 3. Transfer 25.00 from primaryAccountId to newSavingsId
        BigDecimal transferAmount = new BigDecimal("25.00");
        given()
                .spec(apiSpec)
                .queryParam("fromAccountId", primaryAccountId)
                .queryParam("toAccountId", newSavingsId)
                .queryParam("amount", transferAmount.toPlainString())
                .when()
                .post("/transfer")
                .then()
                .statusCode(200)
                .body(containsString("Successfully transferred"));

        // 4. Verify balance delta on destination account
        BigDecimal afterBalance = new BigDecimal(
                given()
                        .spec(apiSpec)
                        .pathParam("accountId", newSavingsId)
                        .when()
                        .get("/accounts/{accountId}")
                        .then()
                        .statusCode(200)
                        .extract()
                        .jsonPath()
                        .getString("balance")
        );

        BigDecimal actualDelta = afterBalance.subtract(beforeBalance);
        Assert.assertEquals(
                actualDelta.compareTo(transferAmount),
                0,
                "Expected balance delta " + transferAmount + " but got " + actualDelta
        );
        logger.info("Verified CRUD transfer delta: before={}, after={}, delta={}", beforeBalance, afterBalance, actualDelta);
    }

    @DataProvider(name = "negativeEndpoints")
    public Object[][] negativeEndpoints() {
        return new Object[][]{
                {"GET", "/accounts/99999999", "Invalid account lookup returns 400/404"},
                {"GET", "/customers/99999999/accounts", "Invalid customer accounts lookup returns 400/404"},
                {"GET", "/login/invalid_user_999/wrong_pass_999", "Invalid login credentials rejected with 400/401/403"},
                {"GET", "/nonexistent-ledger-endpoint", "Unknown route returns 404"},
                {"POST", "/transfer?fromAccountId=99999999&toAccountId=99999998&amount=10.00", "Transfer with nonexistent accounts rejected with 400/404"}
        };
    }

    @Test(priority = 3, dataProvider = "negativeEndpoints", description = "TC-03c: Negative 400/401/403/404 API assertions")
    public void testNegativeAndBoundaryEndpoints(String method, String path, String description) {
        logger.info("Executing negative API test: {} {} ({})", method, path, description);
        Response response = method.equals("POST")
                ? given().spec(apiSpec).when().post(path)
                : given().spec(apiSpec).when().get(path);

        response.then().statusCode(anyOf(is(400), is(401), is(403), is(404)));
        logger.info("Negative check passed with HTTP {} for {}", response.statusCode(), path);
    }
}
