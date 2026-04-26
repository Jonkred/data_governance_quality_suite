def test_dsar_lifecycle(client, auth_header):
    create_resp = client.post(
        "/api/v1/gdpr/dsar",
        headers=auth_header,
        json={"subject_id": "CUST-001", "request_type": "export", "dataset_scope": "orders"},
    )
    assert create_resp.status_code == 201
    dsar_id = create_resp.json()["id"]

    export_resp = client.post(f"/api/v1/gdpr/dsar/{dsar_id}/export", headers=auth_header)
    assert export_resp.status_code == 200

    delete_resp = client.post(f"/api/v1/gdpr/dsar/{dsar_id}/delete", headers=auth_header)
    assert delete_resp.status_code == 200

    list_resp = client.get("/api/v1/gdpr/dsar", headers=auth_header)
    assert list_resp.status_code == 200
    dsars = list_resp.json()
    assert any(item["id"] == dsar_id and item["status"] == "deleted" for item in dsars)


def test_audit_events(client, auth_header):
    resp = client.get("/api/v1/gdpr/audit", headers=auth_header)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
