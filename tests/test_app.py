
from app import app


def test_home_page():
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.get("/")
    assert response.status_code in [200, 302]


def test_login_page():
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.get("/login")
    assert response.status_code == 200


def test_register_page():
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.get("/register")
    assert response.status_code == 200


def test_logout():
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.get("/logout")
    assert response.status_code == 302


def test_dashboard_requires_login():
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.get("/dashboard")
    assert response.status_code == 302


def test_admin_requires_login():
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.get("/admin")
    assert response.status_code == 302


def test_register_empty_form():
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.post("/register", data={})
    assert response.status_code == 200


def test_invalid_login():
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.post(
        "/login",
        data={
            "email": "wrong@example.com",
            "password": "wrongpassword",
        },
    )
    assert response.status_code == 200


def test_register_valid_user():
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.post(
        "/register",
        data={
            "name": "Test User",
            "email": "pytest_test_user_2026@example.com",
            "password": "Test@123456",
            "confirm_password": "Test@123456",
        },
        follow_redirects=False,
    )
    assert response.status_code in [200, 302]


def test_allocate_requires_login():
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.post("/api/allocate", json={})
    assert response.status_code == 401


def test_citizen_cannot_allocate():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 999
        session["role"] = "Citizen"

    response = client.post("/api/allocate", json={})
    assert response.status_code == 403


def test_officer_cannot_allocate():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 2
        session["role"] = "Officer"

    response = client.post("/api/allocate", json={})
    assert response.status_code == 403


def test_ai_match_invalid_incident():
    app.config["TESTING"] = True
    client = app.test_client()
    response = client.get("/api/match/999999")
    assert response.status_code in [401, 403, 404]


def test_ai_match_valid_incident():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.get("/api/match/14")
    assert response.status_code == 200

    data = response.get_json()
    assert data is not None
    assert "recommendation" in data


def test_ai_match_contains_scoring_data():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.get("/api/match/14")
    assert response.status_code == 200

    data = response.get_json()
    assert "ai_prediction" in data
    assert "ai_confidence" in data
    assert "matching_score" in data
    assert "final_score" in data
    assert "recommendation" in data


def test_ai_match_score_values():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.get("/api/match/14")
    assert response.status_code == 200

    data = response.get_json()
    assert 0 <= data["ai_confidence"] <= 100
    assert 0 <= data["matching_score"] <= 100
    assert 0 <= data["final_score"] <= 100


def test_get_incidents():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.get("/api/incidents")
    assert response.status_code == 200

    data = response.get_json()
    assert data is not None


def test_get_resources():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.get("/api/resources")
    assert response.status_code == 200

    data = response.get_json()
    assert data is not None


def test_resources_contains_data():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.get("/api/resources")
    assert response.status_code == 200

    data = response.get_json()
    assert data is not None
    assert isinstance(data, list)


def test_create_incident():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post(
        "/api/incidents",
        json={
            "incident_type": "Flood",
            "description": "Test incident created by pytest",
            "location": "Test Location",
            "latitude": 13.08784,
            "longitude": 80.27847,
            "people_affected": 5,
            "severity": "Low",
        },
    )

    assert response.status_code in [200, 201]
    data = response.get_json()
    assert data is not None


def test_create_incident_invalid_data():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post(
        "/api/incidents",
        json={
            "incident_type": "InvalidType",
            "location": "",
            "people_affected": -5,
            "severity": "InvalidSeverity",
        },
    )

    assert response.status_code == 400


def test_allocate_missing_data():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post("/api/allocate", json={})
    assert response.status_code == 400


def test_allocate_invalid_ids():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post(
        "/api/allocate",
        json={
            "incident_id": 999999,
            "resource_id": 999999,
        },
    )

    assert response.status_code in [400, 404]


def test_allocate_missing_officer_id():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post(
        "/api/allocate",
        json={
            "incident_id": 14,
            "resource_id": 15,
        },
    )

    assert response.status_code == 400

    data = response.get_json()
    assert data is not None
    assert "officer_id" in data["message"]


def test_allocate_invalid_officer():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post(
        "/api/allocate",
        json={
            "incident_id": 14,
            "resource_id": 15,
            "officer_id": 999999,
        },
    )

    assert response.status_code == 404

    data = response.get_json()
    assert data is not None
    assert data["message"] == "Officer not found"


def test_allocate_invalid_incident():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post(
        "/api/allocate",
        json={
            "incident_id": 999999,
            "resource_id": 15,
            "officer_id": 2,
        },
    )

    assert response.status_code == 404

    data = response.get_json()
    assert data is not None
    assert data["message"] == "Incident not found"


def test_allocate_non_officer_user():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post(
        "/api/allocate",
        json={
            "incident_id": 14,
            "resource_id": 15,
            "officer_id": 1,
        },
    )

    assert response.status_code == 400

    data = response.get_json()
    assert data is not None
    assert data["message"] == "Selected user is not an Officer"


def test_allocate_already_assigned_incident():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post(
        "/api/allocate",
        json={
            "incident_id": 14,
            "resource_id": 15,
            "officer_id": 2,
        },
    )

    assert response.status_code == 409

    data = response.get_json()
    assert data is not None
    assert data["message"] == "Incident is not pending"


def test_allocate_missing_incident_id():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post(
        "/api/allocate",
        json={
            "resource_id": 15,
            "officer_id": 2,
        },
    )

    assert response.status_code == 400

    data = response.get_json()
    assert data is not None
    assert "incident_id" in data["message"]


def test_allocate_missing_resource_id():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post(
        "/api/allocate",
        json={
            "incident_id": 14,
            "officer_id": 2,
        },
    )

    assert response.status_code == 400

    data = response.get_json()
    assert data is not None
    assert "resource_id" in data["message"]


def test_allocate_invalid_resource():
    app.config["TESTING"] = True
    client = app.test_client()

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "Admin"

    response = client.post(
        "/api/allocate",
        json={
            "incident_id": 15,
            "resource_id": 999999,
            "officer_id": 2,
        },
    )

    assert response.status_code == 404

    data = response.get_json()
    assert data is not None
    assert data["message"] == "Resource not found"
