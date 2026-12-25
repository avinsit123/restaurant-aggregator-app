from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.errors import register_error_handlers
from app.api.rate_limit import client_ip, limiter
from app.api.routes import router
from app.api.schemas import SearchResponse
from app.config import settings


class FakeSearchService:
    def start(self, query: str, coords) -> SearchResponse:
        return SearchResponse(
            search_id=uuid4(),
            status="ok",
            interpreted_query=query,
            assumptions=[],
            results=[],
        )

    def refine(self, search_id: UUID, message: str, coords) -> SearchResponse:
        return SearchResponse(
            search_id=search_id,
            status="ok",
            interpreted_query=message,
            assumptions=[],
            results=[],
        )


@pytest.fixture(autouse=True)
def reset_limiter():
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    app.state.limiter = limiter
    app.state.search_service = FakeSearchService()
    app.include_router(router)
    register_error_handlers(app)
    return TestClient(app)


def test_client_ip_uses_rightmost_x_forwarded_for():
    request = SimpleNamespace(
        headers={"x-forwarded-for": "198.51.100.1, 203.0.113.9"},
        client=SimpleNamespace(host="127.0.0.1"),
    )
    assert client_ip(request) == "203.0.113.9"


def test_client_ip_falls_back_to_socket_peer():
    request = SimpleNamespace(headers={"x-forwarded-for": " , "}, client=SimpleNamespace(host="10.0.0.5"))
    assert client_ip(request) == "10.0.0.5"


def test_per_ip_limit_is_shared_across_search_and_refine(client: TestClient, monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_per_ip", "2/minute")
    monkeypatch.setattr(settings, "rate_limit_global", "100/day")
    search_id = uuid4()

    first = client.post("/searches", json={"query": "ramen"}, headers={"X-Forwarded-For": "1.1.1.1, 203.0.113.10"})
    second = client.post(
        f"/searches/{search_id}/refinements",
        json={"message": "cheaper"},
        headers={"X-Forwarded-For": "2.2.2.2, 203.0.113.10"},
    )
    blocked = client.post("/searches", json={"query": "tacos"}, headers={"X-Forwarded-For": "3.3.3.3, 203.0.113.10"})
    other_ip = client.post("/searches", json={"query": "tacos"}, headers={"X-Forwarded-For": "203.0.113.11"})

    assert first.status_code == 200
    assert second.status_code == 200
    assert blocked.status_code == 429
    assert blocked.json() == {"detail": "Too many requests. Please try again later."}
    assert other_ip.status_code == 200


def test_global_limit_caps_requests_across_different_ips(client: TestClient, monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_per_ip", "10/minute")
    monkeypatch.setattr(settings, "rate_limit_global", "2/minute")

    r1 = client.post("/searches", json={"query": "ramen"}, headers={"X-Forwarded-For": "203.0.113.20"})
    r2 = client.post("/searches", json={"query": "sushi"}, headers={"X-Forwarded-For": "203.0.113.21"})
    r3 = client.post("/searches", json={"query": "pizza"}, headers={"X-Forwarded-For": "203.0.113.22"})

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429
    assert r3.json() == {"detail": "Too many requests. Please try again later."}


def test_health_is_not_rate_limited(client: TestClient, monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_per_ip", "1/minute")
    monkeypatch.setattr(settings, "rate_limit_global", "1/minute")

    assert client.post("/searches", json={"query": "ramen"}, headers={"X-Forwarded-For": "203.0.113.30"}).status_code == 200
    assert client.post("/searches", json={"query": "tacos"}, headers={"X-Forwarded-For": "203.0.113.30"}).status_code == 429

    for _ in range(5):
        health = client.get("/health", headers={"X-Forwarded-For": "203.0.113.30"})
        assert health.status_code == 200
        assert health.json() == {"status": "ok"}
