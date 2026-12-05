import pytest
from app import create_app


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    return app.test_client()


def auth(client, user="vi", pwd="123"):
    client.post("/register", json={"username": user, "password": pwd})
    client.post("/login", json={"username": user, "password": pwd})


def meal(name="Almoço", when="2026-12-05T12:00:00", on_diet=True):
    return {"name": name, "description": "x", "eaten_at": when, "on_diet": on_diet}


def test_requires_login(client):
    assert client.get("/meals").status_code == 401


def test_crud_and_metrics(client):
    auth(client)
    r = client.post("/meals", json=meal())
    assert r.status_code == 201
    mid = r.get_json()["id"]
    client.post("/meals", json=meal("Pizza", "2026-12-05T20:00:00", False))
    client.post("/meals", json=meal("Salada", "2026-12-06T12:00:00", True))
    client.post("/meals", json=meal("Frango", "2026-12-06T19:00:00", True))

    assert len(client.get("/meals").get_json()) == 4
    assert client.get(f"/meals/{mid}").get_json()["name"] == "Almoço"
    assert client.put(f"/meals/{mid}", json={"name": "Brunch"}).get_json()["name"] == "Brunch"

    m = client.get("/meals/metrics").get_json()
    assert m == {"total_meals": 4, "on_diet": 3, "off_diet": 1, "best_on_diet_streak": 2}

    assert client.delete(f"/meals/{mid}").status_code == 200
    assert client.get(f"/meals/{mid}").status_code == 404


def test_validation(client):
    auth(client)
    assert client.post("/meals", json={"name": "x"}).status_code == 400
    assert client.post("/meals", json=meal(when="ontem")).status_code == 400


def test_user_isolation(client):
    auth(client, "a")
    mid = client.post("/meals", json=meal()).get_json()["id"]
    client.get("/logout")
    auth(client, "b")
    assert client.get(f"/meals/{mid}").status_code == 404
    assert client.delete(f"/meals/{mid}").status_code == 404
