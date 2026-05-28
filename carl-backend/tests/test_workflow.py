from app.models.repair_order import HistoricalJob


def test_sync_and_estimate_workflow(client, db_session):
    db_session.add(
        HistoricalJob(
            vehicle_make="Honda",
            vehicle_model="Accord",
            description="Front brake pad replacement",
            labor_hours=1.5,
            parts_cost=89.99,
            labor_cost=180.0,
            is_canned_job=True,
        )
    )
    db_session.commit()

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
    estimate_id = gen.json()["estimate_id"]
    assert gen.json()["confidence_score"] >= 0

    estimate = client.get(f"/estimates/{estimate_id}")
    assert estimate.status_code == 200
    assert len(estimate.json()["line_items"]) >= 1

    approve = client.post(f"/estimates/{estimate_id}/approve")
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"

    logs = client.get(f"/audit-logs/{ro_id}")
    assert logs.status_code == 200
    assert len(logs.json()) >= 2
