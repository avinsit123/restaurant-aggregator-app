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

from datetime import datetime, timedelta

DAYS_IN_WEEK = 7


def format_price_range(price_range: dict | None) -> str | None:
    
    if price_range is None:
        return None
    start_price = (price_range.get("startPrice", {}) or {}).get("units")
    if start_price is None:
        return None
    
    end_price = (price_range.get("endPrice", {}) or {}).get("units")
    currency_code = (price_range.get("startPrice") or {}).get("currencyCode")
    display_symbol = "$" if currency_code == "USD" else currency_code

    currency_string = display_symbol + " "
    currency_string +=  start_price
    if end_price is not None:
        currency_string += "-" + end_price
    else: 
        currency_string += "+"
    return currency_string


def today_hours(place: dict, now_utc: datetime) -> str | None:
    descriptions = (place.get("currentOpeningHours") or {}).get("weekdayDescriptions")
    offset_minutes = place.get("utcOffsetMinutes")
    if not descriptions or len(descriptions) != DAYS_IN_WEEK or offset_minutes is None:
        return None

    local_now = now_utc + timedelta(minutes=offset_minutes)
    entry = descriptions[local_now.weekday()]

    _, _, hours = entry.partition(": ")
    return hours or None
