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
    assert "ORMLab" in response.text


def test_simulate_modes():
    expected = {"n1": 21, "selectin": 2, "joined": 1}
    for mode, count in expected.items():
        response = client.post("/api/simulate", json={"mode": mode})
        assert response.status_code == 200
        data = response.json()
        assert data["select_count"] == count
        assert data["time_ms"] >= 0
        assert len(data["queries"]) == count


def test_simulate_scales_with_authors():
    response = client.post(
        "/api/simulate",
        json={"mode": "n1", "authors": 5, "books_per_author": 2},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["select_count"] == 6
    assert data["total_books"] == 10


def test_compare():
    response = client.post(
        "/api/compare",
        json={"authors": 5, "books_per_author": 2},
    )
    assert response.status_code == 200
    rows = {row["mode"]: row["select_count"] for row in response.json()["rows"]}
    assert rows == {"n1": 6, "selectin": 2, "joined": 1}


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