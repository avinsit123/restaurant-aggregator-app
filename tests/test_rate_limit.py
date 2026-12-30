from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from starlette.requests import Request
from starlette.testclient import TestClient

from app.api.errors import register_error_handlers
from app.api.rate_limit import get_visitor, limiter
from app.api.routes import router
from app.api.schemas import SearchResponse
from app.config import settings


@pytest.fixture
def client():
    response = SearchResponse(search_id=uuid4(), status="ok", interpreted_query="ramen", assumptions=[], results=[])
    app = FastAPI()
    app.state.limiter = limiter
    app.state.search_service = SimpleNamespace(start=lambda *_: response, refine=lambda *_: response)
    app.include_router(router)
    register_error_handlers(app)
    limiter.reset()
    yield TestClient(app)
    limiter.reset()


def search(client, visitor: str, refine: bool = False):
    path = f"/searches/{uuid4()}/refinements" if refine else "/searches"
    body = {"message": "cheaper"} if refine else {"query": "ramen"}
    return client.post(path, json=body, headers={"X-Forwarded-For": f"6.6.6.6, {visitor}"})


def test_addresses_faked_by_the_caller_are_ignored():
    request = Request({"type": "http", "headers": [(b"x-forwarded-for", b"1.1.1.1, 2.2.2.2, 203.0.113.7")]})
    assert get_visitor(request) == "203.0.113.7"


def test_searches_and_refinements_share_each_visitors_daily_limit(client):
    for number in range(settings.visitor_daily_searches):
        assert search(client, "203.0.113.7", refine=number % 2 == 1).status_code == 200

    response = search(client, "203.0.113.7")
    assert response.status_code == 429
    assert response.json() == {
        "detail": f"You have used your {settings.visitor_daily_searches} searches for today. Please come back tomorrow."
    }
    assert search(client, "203.0.113.8").status_code == 200


def test_the_site_limit_covers_all_visitors(client):
    for number in range(settings.site_daily_searches):
        assert search(client, f"10.0.0.{number}").status_code == 200

    response = search(client, "203.0.113.9")
    assert response.status_code == 429
    assert "The site" in response.json()["detail"]


def test_a_refused_visitor_does_not_use_up_the_sites_searches(client):
    for _ in range(settings.site_daily_searches + 5):
        search(client, "203.0.113.7")

    assert search(client, "203.0.113.8").status_code == 200
