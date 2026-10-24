"""Exercise 5: display helpers.

format_price_range(price_range) turns Google's priceRange into display text.
Google sends units as a string.

    {"startPrice": {"currencyCode": "USD", "units": "20"},
     "endPrice":   {"currencyCode": "USD", "units": "30"}}   -> "$20–30"
    {"startPrice": {"currencyCode": "USD", "units": "100"}}  -> "$100+"  (no end)
    {"startPrice": {"currencyCode": "EUR", "units": "20"},
     "endPrice":   {"currencyCode": "EUR", "units": "30"}}   -> "EUR 20–30"
    None, or no startPrice                                   -> None

today_hours(place, now_utc) returns today's opening hours in the restaurant's
time zone.
    - weekdayDescriptions has seven strings, Monday first: "Monday: 11:00 AM – 10:00 PM".
      Verify the Monday-first order in Google's docs.
    - "Today" is now_utc shifted by utcOffsetMinutes, not the server's day. Cloud Run
      runs on UTC, so 9 pm Monday in Seattle is already Tuesday there.
    - Return the hours without the day name.
    - Return None if hours or offset are missing.
    - now_utc is a parameter, not datetime.now() inside, so a test can pin the time.

    utcOffsetMinutes | now_utc           | returns the entry for
    -420 (Seattle)   | Tuesday 04:00 UTC | Monday (local time is Monday 21:00)
    -420             | Tuesday 18:00 UTC | Tuesday
    330 (India)      | Monday 20:00 UTC  | Tuesday (local time is Tuesday 01:30)

Done when: every example above returns the expected value.
"""

from datetime import datetime


def format_price_range(price_range: dict | None) -> str | None:
    raise NotImplementedError("Exercise 5: see the low-level design")


def today_hours(place: dict, now_utc: datetime) -> str | None:
    raise NotImplementedError("Exercise 5: see the low-level design")
