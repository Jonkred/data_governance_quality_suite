def test_compliance_posture(client, auth_header):
    response = client.get("/api/v1/compliance/posture", headers=auth_header)
    assert response.status_code == 200
    posture = response.json()
    assert "overall_score" in posture
    assert "controls_total" in posture
    assert isinstance(posture["controls"], list)
