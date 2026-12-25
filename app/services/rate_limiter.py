from typing import LiteralString

from psycopg import Connection
from psycopg_pool import ConnectionPool

from app.services.errors import RateLimitError

SITE = "site"
VISITOR_PREFIX = "visitor:"

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS search_counts (
    counter text NOT NULL,
    period text NOT NULL,
    count integer NOT NULL,
    PRIMARY KEY (counter, period)
)
"""
# Days start at midnight Pacific, when Google's own daily quotas reset
TODAY: LiteralString = "to_char(now() AT TIME ZONE 'America/Los_Angeles', 'YYYY-MM-DD')"
THIS_MONTH: LiteralString = "to_char(now() AT TIME ZONE 'America/Los_Angeles', 'YYYY-MM')"
YESTERDAY: LiteralString = "to_char(now() AT TIME ZONE 'America/Los_Angeles' - interval '1 day', 'YYYY-MM-DD')"


class RateLimiter:
    """Counts searches in Postgres, so every Cloud Run instance shares the counts and restarts keep them."""

    def __init__(self, pool: ConnectionPool, visitor_daily: int, site_daily: int, site_monthly: int):
        self._pool = pool
        self._visitor_daily = visitor_daily
        self._site_daily = site_daily
        self._site_monthly = site_monthly

    def setup(self) -> None:
        with self._pool.connection() as connection:
            connection.execute(CREATE_TABLE)

    def consume(self, visitor: str) -> None:
        """Count one search, or raise RateLimitError and count nothing.

        Each update locks its row until the transaction ends, so simultaneous searches can't pass a
        limit together. Raising rolls back the counts already added.
        """
        with self._pool.connection() as connection, connection.transaction():
            if increment(connection, VISITOR_PREFIX + visitor, TODAY) > self._visitor_daily:
                raise RateLimitError(
                    f"You have used your {self._visitor_daily} searches for today. Please come back tomorrow."
                )
            site_today = increment(connection, SITE, TODAY)
            if site_today > self._site_daily:
                raise RateLimitError("The site has reached its search limit for today. Please come back tomorrow.")
            if increment(connection, SITE, THIS_MONTH) > self._site_monthly:
                raise RateLimitError(
                    "The site has reached its search limit for this month. Please come back next month."
                )
            if site_today == 1:
                delete_old_visitors(connection)


def increment(connection: Connection, counter: str, period: LiteralString) -> int:
    row = connection.execute(
        f"""
        INSERT INTO search_counts (counter, period, count) VALUES (%s, {period}, 1)
        ON CONFLICT (counter, period) DO UPDATE SET count = search_counts.count + 1
        RETURNING count
        """,
        (counter,),
    ).fetchone()
    return row["count"]


def delete_old_visitors(connection: Connection) -> None:
    # Visitor counters hold IP addresses, so they are kept no longer than needed
    connection.execute(
        f"DELETE FROM search_counts WHERE starts_with(counter, %s) AND period < {YESTERDAY}", (VISITOR_PREFIX,)
    )
