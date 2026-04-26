def test_quality_requires_auth(client):
    response = client.get("/api/v1/quality/runs")
    assert response.status_code == 401


def test_quality_runs(client, auth_header):
    response = client.get("/api/v1/quality/runs", headers=auth_header)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert {"tool", "dataset", "score"}.issubset(data[0].keys())
