def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["name"] == "Argentina FX Intelligence"


def test_simulation_endpoint(client):
    response = client.post(
        "/api/v1/simulation",
        json={"monthly_salary_eur": 3000, "months": 6},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["monthly_salary_eur"] == 3000
    assert len(data["strategies"]) == 4
    assert data["best_strategy"] in [s["strategy"] for s in data["strategies"]]
