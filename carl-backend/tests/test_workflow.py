def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["service"] == "carl-backend"


def test_sync_and_estimate_workflow(client):
    sync = client.post("/repair-orders/sync")
    assert sync.status_code == 200
    data = sync.json()
    assert data["synced_count"] >= 1
    ro_id = data["repair_order_ids"][0]

    ro = client.get(f"/repair-orders/{ro_id}")
    assert ro.status_code == 200
    assert ro.json()["external_id"]

    gen = client.post(f"/estimates/generate/{ro_id}")
    assert gen.status_code == 200
    estimate = gen.json()["estimate"]
    estimate_id = estimate["id"]
    assert estimate["line_items"]

    approve = client.post(
        f"/estimates/{estimate_id}/approve",
        json={"advisor_email": "advisor@shop.com", "notes": "Looks good"},
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"

    logs = client.get(f"/audit-logs/{ro_id}")
    assert logs.status_code == 200
    event_types = {entry["event_type"] for entry in logs.json()}
    assert "estimate_generated" in event_types
    assert "estimate_approved" in event_types
