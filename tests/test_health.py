from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_schema_endpoint():
    response = client.get("/schema")

    assert response.status_code == 200

    schema = response.json()["tables"]

    assert "accounts" in schema
    assert "merchants" in schema
    assert "categories" in schema
    assert "transactions" in schema

    assert len(schema["transactions"]["foreign_keys"]) == 3
    assert len(schema["transactions"]["columns"]) > 0
