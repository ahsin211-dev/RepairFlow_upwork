def test_openapi_json(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "CARL Backend API"
    assert "/health" in schema["paths"]
    assert "/repair-orders/sync" in schema["paths"]


def test_swagger_ui(client):
    response = client.get("/docs")
    assert response.status_code == 200
    assert "swagger" in response.text.lower()


def test_redoc(client):
    response = client.get("/redoc")
    assert response.status_code == 200


def test_root_redirects_to_docs(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code in (307, 308)
    assert response.headers["location"] == "/docs"
