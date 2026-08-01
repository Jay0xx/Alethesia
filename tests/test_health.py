def test_fastapi_app_starts(client):
    """Test that the FastAPI app starts and is accessible via TestClient."""
    assert client is not None


def test_health_endpoint(client):
    """Test GET /health returns status code 200 and {'status': 'ok'}."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
