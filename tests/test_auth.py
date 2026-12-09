from datetime import timedelta

from flask_jwt_extended import create_access_token
import pytest


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_register_success(client):
    r = client.post(
        "/auth/register", json={"email": "a@example.com", "password": "correct-horse-battery"})
    assert r.status_code == 201
    body = r.get_json()
    assert body["email"] == "a@example.com"
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_duplicate_email_is_409(client):
    payload = {"email": "a@example.com", "password": "correct-horse-battery"}
    client.post("/auth/register", json=payload)
    r = client.post("/auth/register",
                    json={**payload, "email": "A@Example.com"})
    assert r.status_code == 409


def test_register_5_char_password_is_422(client):
    payload = {"email": "b@example.com", "password": "12345"}
    r = client.post("/auth/register", json=payload)
    assert r.status_code == 422


def test_register_too_small_username_is_422(client):
    payload = {"email": "a.s", "password": "correct-password"}
    r = client.post("/auth/register", json=payload)
    assert r.status_code == 422


def test_login_success(client):
    creds = {"email": "a@example.com", "password": "correct-horse-battery"}
    client.post("/auth/register", json=creds)

    r = client.post(
        "/auth/login",
        json={"email": creds["email"], "password": creds["password"]},
    )

    assert r.status_code == 200
    body = r.get_json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert "password" not in body
    assert "hashed_password" not in body


def test_login_wrong_password_and_unknown_email(client):
    client.post(
        "/auth/register",
        json={"email": "a@example.com", "password": "correct-horse-battery"},
    )

    wrong_pw = client.post(
        "/auth/login", json={"email": "a@example.com", "password": "wrong-password"}
    )
    unknown = client.post(
        "/auth/login",
        json={"email": "nobody@example.com",
              "password": "correct-horse-battery"},
    )

    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.get_json() == unknown.get_json()


def test_me_without_token_is_401(client):
    r = client.get("/auth/me")
    assert r.status_code == 401


def test_me_with_token_success(client, make_headers):
    headers = make_headers("a@example.com")

    r = client.get("/auth/me", headers=headers)

    assert r.status_code == 200
    assert r.get_json()["email"] == "a@example.com"


def test_me_changed_token_is_401(client, make_headers):
    token = make_headers("a@example.com")["Authorization"].split()[1]

    r = client.get(
        "/auth/me", headers={"Authorization": f"Bearer {token[:-1]}"})

    assert r.status_code == 401


@pytest.mark.parametrize(
    "delta, expected",
    [(timedelta(minutes=5), 200), (timedelta(minutes=-5), 401)],
)
def test_me_token_expiry(client, delta, expected):
    r = client.post(
        "/auth/register",
        json={"email": "a@example.com", "password": "correct-horse-battery"},
    )
    user_id = r.get_json()["id"]
    token = create_access_token(identity=str(user_id), expires_delta=delta)

    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert r.status_code == expected


def test_validation_error_does_not_echo_input(client):
    r = client.post("/auth/register",
                    json={"email": "b@example.com", "password": "12345"})
    assert r.status_code == 422
    assert "12345" not in r.get_data(as_text=True)


def test_openapi_document_lists_all_endpoints(client):
    r = client.get("/openapi/openapi.json")
    assert r.status_code == 200
    paths = r.get_json()["paths"]
    assert {"/auth/register", "/auth/login", "/auth/me",
            "/tasks", "/tasks/{task_id}", "/health"} <= set(paths)


def test_root_redirects_to_docs(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code in (301, 302, 307, 308)
    assert r.headers["Location"].endswith("/openapi/swagger")
    assert "/" not in client.get("/openapi/openapi.json").get_json()["paths"]
