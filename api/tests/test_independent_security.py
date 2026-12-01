
import pytest
from app import app, db


# Fixture: prepares a test client before each test runs.
# This allows us to send requests to the Flask API without starting a server.
@pytest.fixture
def client():

    # Enable testing mode in Flask.
    app.config["TESTING"] = True

    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"

    # Create an application context so database operations can run.
    with app.app_context():

        # Remove existing database tables and recreate them for testing.
        db.drop_all()
        db.create_all()

        # Create a Flask test client to simulate API requests.
        with app.test_client() as client:
            yield client

        # Clean up the database session after the test.
        db.session.remove()

        # Remove the test database tables.
        db.drop_all()


# Test 1: Check that the API rejects incorrectly formatted JSON.
def test_malformed_json_is_rejected(client):

    # Send an incomplete JSON request to the support requests endpoint.
    response = client.post(
        "/api/requests",
        data='{"description": "Needs help"',
        content_type="application/json"
    )

    # The API should return an error because the JSON is malformed.
    assert response.status_code in (400, 415)


# Test 2: Check that the API handles requests for IDs that do not exist.
def test_unknown_request_id_returns_not_found(client):

    # Request a support request with an ID that should not exist.
    response = client.get("/api/requests/99999")

    # HTTP 404 means the requested resource could not be found.
    assert response.status_code == 404


# Test 3: Check that the API rejects a non-numeric request ID.
def test_request_id_with_wrong_type_is_rejected(client):

    # Attempt to retrieve a request using letters instead of a number.
    response = client.get("/api/requests/abc")

    # The Flask route expects an integer ID, so this should return 404.
    assert response.status_code == 404


# Test 4: Check that the API rejects descriptions that are not text.
def test_create_request_rejects_numeric_description(client):

    # Send a request with a number instead of a text description.
    response = client.post(
        "/api/requests",
        json={
            "description": 12345,
            "category": "Welfare",
            "area": "Bolton",
            "priority": "medium"
        }
    )

    # HTTP 400 means the API has rejected the invalid input.
    assert response.status_code == 400


# Test 5: Check that SQL injection-style input is treated as ordinary text.
def test_sql_injection_input_is_handled_safely(client):

    # This string resembles an SQL injection attempt.
    # It should be stored as data, not executed as a database command.
    malicious_input = "' OR '1'='1"

    # Submit the suspicious text as a support request description.
    response = client.post(
        "/api/requests",
        json={
            "description": malicious_input,
            "category": "Welfare",
            "area": "Bolton",
            "priority": "medium"
        }
    )

    # The API should accept the text as a normal description.
    assert response.status_code == 201

    # Check that the original text is returned unchanged.
    assert response.json["description"] == malicious_input

    # Retrieve all support requests from the API.
    get_response = client.get("/api/requests")

    # Confirm that the API successfully returned the requests.
    assert get_response.status_code == 200

    # Confirm that the suspicious string was stored as ordinary text.
    assert any(
        request["description"] == malicious_input
        for request in get_response.json
    )


# Test 6: Check that script injection-style input is treated as text by the API.
def test_script_injection_input_is_handled_safely(client):

    # This string represents a simple JavaScript injection attempt.
    malicious_input = "<script>alert('XSS')</script>"

    # Submit the script-like content as a support request description.
    response = client.post(
        "/api/requests",
        json={
            "description": malicious_input,
            "category": "Welfare",
            "area": "Bolton",
            "priority": "medium"
        }
    )

    # The API currently accepts the description as text.
    assert response.status_code == 201

    # Confirm that the API returns the exact text submitted.
    assert response.json["description"] == malicious_input

# Test 7: Check how the API handles an extremely long description.
def test_very_long_description_is_currently_accepted(client):

    # Generate a description containing 100,000 characters.
    long_description = "A" * 100000

    # Submit the very long description to the API.
    response = client.post(
        "/api/requests",
        json={
            "description": long_description,
            "category": "Welfare",
            "area": "Bolton",
            "priority": "medium"
        }
    )

    # The current API accepts this description because no maximum
    # description length has been implemented.
    assert response.status_code == 201

    # Confirm that all 100,000 characters were returned.
    assert len(response.json["description"]) == 100000
