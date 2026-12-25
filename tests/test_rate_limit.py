"""Runs real SQL, so it needs a throwaway Postgres: set TEST_DATABASE_URL, never the live database."""

import os
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from starlette.requests import Request

from app.api import rate_limit
from app.api.rate_limit import get_visitor, limit_searches

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
needs_postgres = pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is not set")


def request_from(forwarded_for: str, pool=None) -> Request:
    app = SimpleNamespace(state=SimpleNamespace(db_pool=pool))
    return Request({"type": "http", "headers": [(b"x-forwarded-for", forwarded_for.encode())], "app": app})


def test_addresses_faked_by_the_caller_are_ignored():
    assert get_visitor(request_from("1.1.1.1, 2.2.2.2, 203.0.113.7")) == "203.0.113.7"


@pytest.fixture
def pool():
    kwargs = {"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row}
    with ConnectionPool(TEST_DATABASE_URL, kwargs=kwargs) as pool:
        with pool.connection() as connection:
            connection.execute("DROP TABLE IF EXISTS search_log")
            connection.execute(rate_limit.CREATE_TABLE)
        yield pool


def set_limits(monkeypatch, visitor_daily=100, site_daily=100, site_monthly=100):
    monkeypatch.setattr(
        rate_limit,
        "settings",
        SimpleNamespace(
            visitor_daily_searches=visitor_daily, site_daily_searches=site_daily, site_monthly_searches=site_monthly
        ),
    )


@needs_postgres
def test_each_visitor_has_their_own_limit(pool, monkeypatch):
    set_limits(monkeypatch, visitor_daily=2)
    limit_searches(request_from("a", pool))
    limit_searches(request_from("a", pool))

    with pytest.raises(HTTPException, match="your 2 searches"):
        limit_searches(request_from("a", pool))
    limit_searches(request_from("b", pool))


@needs_postgres
@pytest.mark.parametrize("limits", [{"site_daily": 2}, {"site_monthly": 2}])
def test_the_site_limits_cover_all_visitors(pool, monkeypatch, limits):
    set_limits(monkeypatch, **limits)
    limit_searches(request_from("a", pool))
    limit_searches(request_from("b", pool))

    with pytest.raises(HTTPException, match="The site"):
        limit_searches(request_from("c", pool))


@needs_postgres
def test_last_months_searches_do_not_count_and_are_deleted(pool, monkeypatch):
    set_limits(monkeypatch, visitor_daily=1, site_daily=1, site_monthly=1)
    with pool.connection() as connection:
        connection.execute("INSERT INTO search_log VALUES ('a', now() - interval '32 days')")

    limit_searches(request_from("a", pool))

    with pool.connection() as connection:
        assert connection.execute("SELECT count(*) AS rows FROM search_log").fetchone()["rows"] == 1
