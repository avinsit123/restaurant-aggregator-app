"""These run real SQL, so they need a throwaway Postgres: set TEST_DATABASE_URL, never the live database."""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.services.errors import RateLimitError
from app.services.rate_limiter import RateLimiter

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL is not set")


@pytest.fixture
def pool():
    # Same connection settings as main.build_pool.
    kwargs = {"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row}
    with ConnectionPool(TEST_DATABASE_URL, max_size=10, kwargs=kwargs) as pool:
        with pool.connection() as connection:
            connection.execute("DROP TABLE IF EXISTS search_counts")
        yield pool


def build_limiter(pool, visitor_daily=100, site_daily=100, site_monthly=100) -> RateLimiter:
    limiter = RateLimiter(pool, visitor_daily=visitor_daily, site_daily=site_daily, site_monthly=site_monthly)
    limiter.setup()
    return limiter


def site_counts(pool) -> list[int]:
    with pool.connection() as connection:
        rows = connection.execute("SELECT count FROM search_counts WHERE counter = 'site'").fetchall()
    return [row["count"] for row in rows]


def test_each_visitor_has_their_own_limit(pool):
    limiter = build_limiter(pool, visitor_daily=2)
    limiter.consume("a")
    limiter.consume("a")

    with pytest.raises(RateLimitError, match="your 2 searches"):
        limiter.consume("a")
    limiter.consume("b")


def test_a_refused_visitor_does_not_use_up_the_sites_searches(pool):
    limiter = build_limiter(pool, visitor_daily=1)
    limiter.consume("a")
    for _ in range(5):
        with pytest.raises(RateLimitError):
            limiter.consume("a")

    assert site_counts(pool) == [1, 1]


@pytest.mark.parametrize(("limits", "message"), [({"site_daily": 2}, "today"), ({"site_monthly": 2}, "this month")])
def test_the_site_limits_cover_all_visitors(pool, limits, message):
    limiter = build_limiter(pool, **limits)
    limiter.consume("a")
    limiter.consume("b")

    with pytest.raises(RateLimitError, match=message):
        limiter.consume("c")


def test_a_site_limit_of_zero_turns_searching_off(pool):
    with pytest.raises(RateLimitError):
        build_limiter(pool, site_daily=0).consume("a")


def test_yesterdays_searches_do_not_count_today_but_do_count_this_month(pool):
    limiter = build_limiter(pool, visitor_daily=1, site_daily=1, site_monthly=2)
    limiter.consume("a")
    with pool.connection() as connection:
        connection.execute("UPDATE search_counts SET period = '2020-01-01' WHERE length(period) = 10")

    limiter.consume("a")
    with pool.connection() as connection:
        connection.execute("UPDATE search_counts SET period = '2020-01-02' WHERE length(period) = 10 AND period > '2021'")
    with pytest.raises(RateLimitError, match="this month"):
        limiter.consume("a")


def test_the_first_search_of_a_day_deletes_old_addresses(pool):
    limiter = build_limiter(pool)
    limiter.consume("old")
    with pool.connection() as connection:
        connection.execute("UPDATE search_counts SET period = '2020-01-01' WHERE length(period) = 10")

    limiter.consume("new")

    with pool.connection() as connection:
        rows = connection.execute("SELECT counter FROM search_counts WHERE counter LIKE 'visitor:%'").fetchall()
    assert [row["counter"] for row in rows] == ["visitor:new"]


def test_simultaneous_searches_cannot_pass_the_limit_together(pool):
    limiter = build_limiter(pool, site_daily=10)

    def try_search(number: int) -> bool:
        try:
            limiter.consume(f"visitor-{number}")
            return True
        except RateLimitError:
            return False

    with ThreadPoolExecutor(max_workers=20) as executor:
        allowed = list(executor.map(try_search, range(40)))

    assert sum(allowed) == 10
