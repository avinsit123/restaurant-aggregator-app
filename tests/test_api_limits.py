from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from starlette.requests import Request
from starlette.testclient import TestClient

from app.api.deps import get_visitor
from app.api.errors import register_error_handlers
from app.api.routes import router
from app.services.errors import RateLimitError


def request_with(*forwarded_for: str) -> Request:
    headers = [(b"x-forwarded-for", value.encode()) for value in forwarded_for]
    return Request({"type": "http", "headers": headers, "client": ("169.254.1.1", 1234)})


@pytest.mark.parametrize(
    ("forwarded_for", "visitor"),
    [
        (["203.0.113.7"], "203.0.113.7"),
        # Everything before the last entry can be faked by the caller
        (["1.1.1.1, 2.2.2.2, 203.0.113.7"], "203.0.113.7"),
        (["1.1.1.1", "203.0.113.7"], "203.0.113.7"),
        (["2001:db8:1:2:aaaa::1"], "2001:db8:1:2::/64"),
        (["2001:db8:1:2:bbbb::9"], "2001:db8:1:2::/64"),
        ([], "169.254.1.1"),
        (["not an address"], "169.254.1.1"),
    ],
)
def test_visitor_is_the_address_cloud_run_added(forwarded_for, visitor):
    assert get_visitor(request_with(*forwarded_for)) == visitor


def test_a_reached_limit_returns_429_with_its_message_and_invalid_requests_never_count():
    visitors = []

    def start(query, coords, visitor):
        visitors.append(visitor)
        raise RateLimitError("Please come back tomorrow.")

    app = FastAPI()
    app.include_router(router)
    register_error_handlers(app)
    app.state.search_service = SimpleNamespace(start=start)
    client = TestClient(app)
    headers = {"X-Forwarded-For": "1.1.1.1, 203.0.113.7"}

    assert client.post("/searches", json={"query": ""}, headers=headers).status_code == 422
    assert visitors == []

    response = client.post("/searches", json={"query": "ramen"}, headers=headers)
    assert response.status_code == 429
    assert response.json() == {"detail": "Please come back tomorrow."}
    assert visitors == ["203.0.113.7"]
