from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_query_endpoint():
    mock_result = {
        "question": "Show me the 10 most recent transactions",
        "sql": "SELECT * FROM transactions LIMIT 10",
        "results": [{"id": 1, "amount": "25.50"}],
        "row_count": 1,
        "processing_time": 1.25,
    }

    with patch(
        "app.api.routes.process_question",
        return_value=mock_result,
    ):
        response = client.post(
            "/query",
            json={"question": "Show me the 10 most recent transactions"},
        )

    assert response.status_code == 200
    assert response.json() == mock_result


def test_query_endpoint_handles_value_error():
    with patch(
        "app.api.routes.process_question",
        side_effect=ValueError("SQL validation failed"),
    ):
        response = client.post(
            "/query",
            json={"question": "Show me unsafe data"},
        )

    assert response.status_code == 400
    assert response.json()["detail"] == "SQL validation failed"
