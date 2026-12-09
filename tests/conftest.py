import pytest
from app import create_app
from app.extensions import db
from dotenv import load_dotenv

load_dotenv()


@pytest.fixture
def app():
    app = create_app("app.config.TestConfig")
    with app.app_context():
        assert db.engine.url.database.endswith(
            "_test"), "Tests must use *_test database"
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def make_headers(client):
    def _make(email="a@example.com", password="correct-horse-battery"):
        client.post("/auth/register",
                    json={"email": email, "password": password})
        r = client.post(
            "/auth/login", json={"email": email, "password": password})
        return {"Authorization": f"Bearer {r.get_json()['access_token']}"}

    return _make
