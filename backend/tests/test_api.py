import pytest
from fastapi.testclient import TestClient

from app.llm.base import LLMProviderError
from app.main import create_app
from tests.doubles import ScriptedProvider


@pytest.fixture
def client(repository) -> TestClient:
    return TestClient(create_app(repository=repository))


def test_health_reports_the_provider(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok", "provider": "fake"}


def test_ask_returns_a_typed_spec(client: TestClient) -> None:
    response = client.post("/api/ask", json={"question": "Top 5 products by revenue"})
    assert response.status_code == 200
    body = response.json()
    chart = body["spec"]["blocks"][0]
    assert chart["type"] == "chart" and chart["chart_type"] == "bar"
    assert len(chart["points"]) == 5
    values = [point["value"] for point in chart["points"]]
    assert values == sorted(values, reverse=True)
    assert body["meta"] == {"provider": "fake", "attempts": 1, "repaired": False,
                            "fallback": False}


@pytest.mark.parametrize("payload", [{}, {"question": ""}, {"question": "x" * 501},
                                     {"question": "hi", "admin": True}])
def test_ask_validates_the_request(client: TestClient, payload: dict) -> None:
    assert client.post("/api/ask", json=payload).status_code == 422


def test_explore_endpoint(client: TestClient) -> None:
    response = client.post("/api/explore", json={"group_by": "channel", "view": "table"})
    assert response.status_code == 200
    assert response.json()["spec"]["blocks"][0]["type"] == "table"


def test_explore_rejects_unknown_fields(client: TestClient) -> None:
    response = client.post("/api/explore", json={"customer": "ACME"})
    assert response.status_code == 422


def test_explore_rejects_unknown_metric(client: TestClient) -> None:
    response = client.post("/api/explore", json={"metric": "profit"})
    assert response.status_code == 422


def test_explore_rejects_unknown_filter_value(client: TestClient) -> None:
    response = client.post("/api/explore", json={"region": "Atlantis"})
    assert response.status_code == 422
    assert "Atlantis" in response.json()["detail"]


def test_schema_and_suggestions(client: TestClient) -> None:
    assert "UiSpec" in client.get("/api/schema").json()["title"]
    assert len(client.get("/api/suggestions").json()["questions"]) >= 3


def test_provider_outage_still_answers_with_text(repository) -> None:
    app = create_app(repository=repository,
                     provider=ScriptedProvider(LLMProviderError("down")))
    body = TestClient(app).post("/api/ask", json={"question": "hi"}).json()
    assert body["meta"]["fallback"] is True
    assert body["spec"]["blocks"][0]["type"] == "text"
