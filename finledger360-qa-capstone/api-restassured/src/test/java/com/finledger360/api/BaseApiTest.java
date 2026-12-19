package com.finledger360.api;

import io.restassured.RestAssured;
import io.restassured.builder.RequestSpecBuilder;
import io.restassured.filter.log.LogDetail;
import io.restassured.http.ContentType;
import io.restassured.path.json.JsonPath;
import io.restassured.response.Response;
import io.restassured.specification.RequestSpecification;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.testng.annotations.BeforeClass;

import java.util.List;

import static io.restassured.RestAssured.given;

/**
 * Base REST Assured configuration and reusable ParaBank banking API helpers.
 */
public class BaseApiTest {

    protected static final Logger logger = LogManager.getLogger(BaseApiTest.class);
    protected RequestSpecification apiSpec;
    protected String baseUri;
    protected int customerId;
    protected int primaryAccountId;

    @BeforeClass(alwaysRun = true)
    public void setupApiClient() {
        baseUri = System.getProperty(
                "apiBaseUrl",
                "https://parabank.parasoft.com/parabank/services/bank"
        );
        RestAssured.baseURI = baseUri;

        apiSpec = new RequestSpecBuilder()
                .setBaseUri(baseUri)
                .setAccept(ContentType.JSON)
                .setContentType(ContentType.JSON)
                .addHeader("X-FinLedger-Client", "rest-assured-qa-suite")
                .log(LogDetail.URI)
                .build();

        String username = System.getProperty("parabankUser", "john");
        String password = System.getProperty("parabankPass", "demo");

        Response loginResponse = given()
                .spec(apiSpec)
                .pathParam("username", username)
                .pathParam("password", password)
                .when()
                .get("/login/{username}/{password}")
                .then()
                .statusCode(200)
                .extract()
                .response();

        customerId = loginResponse.jsonPath().getInt("id");
        logger.info("Authenticated ParaBank customerId={} via {}", customerId, baseUri);

        Response accountsResponse = given()
                .spec(apiSpec)
                .pathParam("customerId", customerId)
                .when()
                .get("/customers/{customerId}/accounts")
                .then()
                .statusCode(200)
                .extract()
                .response();

        JsonPath jp = accountsResponse.jsonPath();
        List<Integer> ids = jp.getList("id");
        primaryAccountId = ids.get(0);
        logger.info("Loaded {} accounts for customerId={}, primaryAccountId={}", ids.size(), customerId, primaryAccountId);
    }
}
