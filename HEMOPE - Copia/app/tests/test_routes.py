from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_docs_endpoint():
    response = client.get("/docs")
    assert response.status_code == 200
    assert b"Swagger UI" in response.content


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    json = response.json()
    assert json["status"] == "healthy"
    assert json["database"] == "connected"


def test_cache_test():
    response = client.get("/cache-test")
    assert response.status_code == 200
    json = response.json()
    assert "valor_recuperado" in json
    assert json["valor_recuperado"] == "ativo"
