from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_index():
    response = client.get("/")
    assert response.status_code == 200
    assert "ORM Lab" in response.text


def test_simulate_modes():
    expected = {"n1": 21, "selectin": 2, "joined": 1}
    for mode, count in expected.items():
        response = client.post("/api/simulate", json={"mode": mode})
        assert response.status_code == 200
        data = response.json()
        assert data["select_count"] == count
        assert data["time_ms"] >= 0
        assert len(data["queries"]) == count


def test_benchmark():
    response = client.get("/api/benchmark")
    assert response.status_code == 200
    data = response.json()
    assert len(data["rows"]) == 3
    assert {row["mode"] for row in data["rows"]} == {"n1", "selectin", "joined"}


def test_authors():
    response = client.get("/api/authors")
    assert response.status_code == 200
    data = response.json()
    assert len(data["authors"]) == 5
    assert all(len(author["books"]) == 3 for author in data["authors"])