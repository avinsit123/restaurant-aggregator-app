"""Limits searches per visitor and for the whole site, because every search costs money.

Each search is one row in Neon. Counting rows there, not in memory, keeps the limits right when
Cloud Run restarts or runs several instances.
"""

from fastapi import HTTPException, Request

from app.config import settings

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS search_log (visitor text NOT NULL, created_at timestamptz NOT NULL DEFAULT now())
"""
# Days and months start at midnight Pacific, when Google's own daily quotas reset
DELETE_OLD = """
DELETE FROM search_log
WHERE created_at < date_trunc('month', now(), 'America/Los_Angeles')
"""
COUNT = """
SELECT count(*) AS site_month,
       count(*) FILTER (WHERE today) AS site_today,
       count(*) FILTER (WHERE today AND visitor = %s) AS visitor_today
FROM (SELECT visitor, created_at >= date_trunc('day', now(), 'America/Los_Angeles') AS today FROM search_log) AS log
"""


def limit_searches(request: Request) -> None:
    """Endpoint dependency: record this search, or answer 429 if a limit is reached."""
    visitor = get_visitor(request)
    with request.app.state.db_pool.connection() as connection:
        connection.execute(DELETE_OLD)
        used = connection.execute(COUNT, (visitor,)).fetchone()
        if used["visitor_today"] >= settings.visitor_daily_searches:
            raise HTTPException(
                429, f"You have used your {settings.visitor_daily_searches} searches for today. Please come back tomorrow."
            )
        if used["site_today"] >= settings.site_daily_searches or used["site_month"] >= settings.site_monthly_searches:
            raise HTTPException(429, "The site has reached its search limit. Please come back later.")
        connection.execute("INSERT INTO search_log (visitor) VALUES (%s)", (visitor,))


def get_visitor(request: Request) -> str:
    # Cloud Run adds the caller's IP address as the last entry. Callers can fake the entries before it
    forwarded = request.headers.getlist("x-forwarded-for")
    return forwarded[-1].split(",")[-1].strip() if forwarded else request.client.host
