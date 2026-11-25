import hashlib
import inspect
import logging
import re
from datetime import datetime, timezone
from typing import Literal

import requests
from langchain_core.tools import StructuredTool
from pydantic import BaseModel

logger = logging.getLogger(__name__)

from app.agent.formatting import format_price_range, today_hours
from app.agent.geocoding import GoogleApiError, SearchArea, distance_miles, geocoder, request_google, search_area
from app.agent.models import Restaurant
from app.config import settings

GOOGLE_PLACES_BASE_URL = "https://places.googleapis.com"
GOOGLE_PRICE_LEVELS = (
    "PRICE_LEVEL_INEXPENSIVE",
    "PRICE_LEVEL_MODERATE",
    "PRICE_LEVEL_EXPENSIVE",
    "PRICE_LEVEL_VERY_EXPENSIVE",
)
GOOGLE_PRICE_LEVEL_TO_TIER = {level: tier for tier, level in enumerate(GOOGLE_PRICE_LEVELS, start=1)}
# Google boolean attribute -> label the model sees in `features` / `lacks`
GOOGLE_ATTRIBUTE_LABELS = {
    "outdoorSeating": "outdoor seating",
    "goodForGroups": "group-friendly",
    "goodForChildren": "kid-friendly",
    "menuForChildren": "kids menu",
    "reservable": "reservations",
    "servesVegetarianFood": "vegetarian options",
    "allowsDogs": "dog-friendly",
    "liveMusic": "live music",
    "servesCocktails": "cocktails",
    "servesBeer": "beer",
    "servesWine": "wine",
    "servesCoffee": "coffee",
    "servesDessert": "dessert",
    "servesBreakfast": "breakfast",
    "servesBrunch": "brunch",
    "servesLunch": "lunch",
    "servesDinner": "dinner",
}
CLOSED_BUSINESS_STATUSES = {"CLOSED_PERMANENTLY", "CLOSED_TEMPORARILY"}
SUMMARY_MAX_CHARS = 300
# Enterprise + Atmosphere tier: one search is billed at the highest tier among these fields
GOOGLE_FIELD_MASK = ",".join(
    f"places.{field}"
    for field in (
        "id", "displayName", "shortFormattedAddress", "location", "types",
        "primaryTypeDisplayName", "businessStatus", "googleMapsUri",
        "rating", "userRatingCount", "priceLevel", "priceRange",
        "reviewSummary", "generativeSummary", "editorialSummary",
        "parkingOptions", *GOOGLE_ATTRIBUTE_LABELS,
        "nationalPhoneNumber", "websiteUri", "currentOpeningHours", "utcOffsetMinutes",
    )
)
# Fields that live on the artifact for the frontend but are excluded from the model's
# text in search results. website is sent to both: the model needs it to call browse_website,
# and the frontend renders it.
FRONTEND_ONLY_FIELDS = {"coords", "maps_url", "provider_id", "today_hours", "phone"}
SHORT_ID_LENGTH = 6
# Google tags nearly every result with these; they cost tokens and carry no signal
GENERIC_GOOGLE_TYPES = {"restaurant", "food", "point_of_interest", "establishment"}


def _search_google_places(
    text_query: str,
    location: str,
    max_price_tier: Literal[1, 2, 3, 4] | None = None,
    within_miles: float | None = None,
) -> tuple[str, list[Restaurant]]:
    """Search Google Places Text Search for restaurants matching a natural-language request.

    Google interprets full sentences and ranks results by relevance, so describe what
    the user wants: cuisine, dishes, vibe, occasion and dietary needs, e.g.
    "quiet vegan ramen spot good for a date". Returns at most 20 open places, each with
    rating, price tier, a short summary and confirmed features/lacks when Google has them.

    Args:
        text_query: Natural-language description of one kind of place, e.g. "spicy
            vegetarian food". Do not include the location or several place names.
        location: Neighborhood, city or address including the city, e.g. "Capitol Hill,
            Seattle". Results are restricted to this area. Never "near me".
        max_price_tier: Price ceiling using Google's price levels: 1 = inexpensive,
            2 = moderately priced, 3 = expensive, 4 = very expensive. Results include
            every level up to the ceiling. Google publishes no dollar ranges; as a rough
            guide 1 is under ~$25 per person, 2 is $25-50, 3 is $50-100, 4 is over $100.
            Setting it may drop places with no price data, so set it only when the user
            states or clearly implies a budget ("cheap" -> 1, "under $40" -> 2).
        within_miles: Only when the user states a distance, e.g. "within 2 miles" -> 2.
            Omit it otherwise; the search then covers the whole location.
    """
    try:
        area = search_area(location, within_miles, geocoder)
        if area is None:
            return unresolved_location_text(location), []
        places = fetch_places(text_query, area, max_price_tier)
    except GoogleApiError as error:
        return search_failed_text(error), []

    restaurants = normalize_google_results(places, datetime.now(timezone.utc))
    restaurants = apply_search_area(restaurants, area)
    return to_model_text(restaurants, area), restaurants


def field_guide(model: type[BaseModel], exclude: set[str]) -> str:
    return "\n".join(
        f"- {name}: {field.description}"
        for name, field in model.model_fields.items()
        if name not in exclude and field.description
    )


# The model never sees a tool's output schema, so field meanings go into the tool's description
SEARCH_DOCSTRING = inspect.getdoc(_search_google_places).split("\n\nArgs:")[0]
TOOL_DESCRIPTION = (
    SEARCH_DOCSTRING
    + "\n\nEach result starts with a line naming the area that was searched. "
    + "Each row after it has these fields:\n"
    + field_guide(Restaurant, FRONTEND_ONLY_FIELDS)
)

search_google_places = StructuredTool.from_function(
    func=_search_google_places,
    name="search_google_places",
    description=TOOL_DESCRIPTION,
    response_format="content_and_artifact",
    parse_docstring=True,
)

BROWSE_MAX_CHARS = 800
BROWSE_GOOD_ENOUGH_CHARS = 600
BROWSE_TIMEOUT_SECONDS = 8
# Common paths that typically hold a menu, food, or hours page
_MENU_PATH_CANDIDATES = ("/menu", "/food", "/our-menu", "/dinner", "/lunch", "/brunch", "/hours")
# Headings that suggest a section is about food, menu items, dietary info, or hours
_MENU_HEADING = re.compile(
    r"(?i)^(?:menu|\S*\s?(?:starters|appetizers?|mains?|entr[ée]es?|sides?|desserts?|drinks?|"
    r"specials?|signature|ramen|tacos?|burritos?|dosa|curry|biryani|noodles?|"
    r"rice|soup|salads?|filling|extras?|toppings?|"
    r"hours?|location|contact|about|order|reservations?|catering|events?|"
    r"beverages?|cocktails?|beer|wine|sake|tea|coffee))(?:\b|$)",
)
_MENU_SECTION_START = re.compile(
    r"(?i)^(?:##?#?\s*)?(?:menu|our menu|food menu|dinner menu|lunch menu|brunch menu|"
    r"starters|appetizers|mains|entr[ée]es|sides|desserts|drinks|"
    r"signature|chef.s special)"
)
_FILLER_LINE = re.compile(r"(?i)^\s*(?:skip to|toggle navigation|scroll|load more|"
                          r"©|privacy policy|terms|all rights reserved|"
                          r"powered by|website design|web development)", )


def _browse_website(website_url: str) -> str:
    """Fetch a restaurant's website to find its menu, dietary options, hours, or pricing.

    Internally fetches the page, strips boilerplate, and returns a compact summary of
    food-related content. Use this to verify claims about cuisine type, dietary options,
    or menu variety before marking them as caveats.

    Args:
        website_url: Full URL from a search result's website field (e.g. "https://menyamuso.us").
    """
    logger.info("browse_website: fetching %s", website_url)
    homepage_html = _fetch_raw(website_url)
    if homepage_html is None:
        logger.info("browse_website: %s unreachable", website_url)
        return "Could not reach this website. Answer with the search results you have."

    homepage_content = _extract_menu_lines(homepage_html)
    homepage_lines = len(homepage_content) if homepage_content else 0
    homepage_chars = sum(len(line) for line in homepage_content) if homepage_content else 0
    discovered = _discover_menu_paths(homepage_html, website_url)
    logger.info("browse_website: %s → homepage %d lines (%d chars), found %d menu path(s)",
                website_url, homepage_lines, homepage_chars, len(discovered))

    # If the homepage already has enough content, return it without fetching sub-pages
    if homepage_chars >= BROWSE_GOOD_ENOUGH_CHARS:
        result = _format_content(homepage_content)
        logger.info("browse_website: homepage has enough content (%d chars), skipping sub-pages", len(result))
        return result

    to_try: list[str] = [p for p in discovered if p != website_url]
    for stem in _MENU_PATH_CANDIDATES:
        candidate = website_url.rstrip("/") + stem
        if candidate not in to_try:
            to_try.append(candidate)

    best = homepage_content
    best_source = website_url
    for path in to_try[:8]:
        html = _fetch_raw(path)
        if html is None:
            continue
        content = _extract_menu_lines(html)
        if content and (best is None or len(content) > len(best)):
            previous = best_source
            best = content
            best_source = path
            logger.info("browse_website: %s → %d lines (better than %s)", path, len(content), previous)
        # Early exit once the best candidate holds enough text to be useful
        if best and sum(len(line) for line in best) >= BROWSE_GOOD_ENOUGH_CHARS:
            break

    if best:
        result = _format_content(best)
        logger.info("browse_website: returning %d chars from %s", len(result), best_source)
        return result

    logger.info("browse_website: no menu content found for %s", website_url)
    return "No menu or food information found on this website."


def _fetch_raw(url: str) -> str | None:
    """Fetch a URL and return raw HTML. Returns None on any failure."""
    try:
        response = requests.get(url, timeout=BROWSE_TIMEOUT_SECONDS, headers={
            "User-Agent": "RestaurantFinder/1.0 (restaurant search agent)",
            "Accept": "text/html,text/plain,*/*",
        })
        response.raise_for_status()
    except requests.Timeout:
        logger.info("browse_website: %s timed out after %ds", url, BROWSE_TIMEOUT_SECONDS)
        return None
    except requests.RequestException:
        logger.info("browse_website: %s request failed", url)
        return None
    text = response.text
    if len(text) < 200:
        logger.info("browse_website: %s returned only %d bytes (too short)", url, len(text))
        return None
    logger.info("browse_website: %s → %d bytes", url, len(text))
    return text


def _format_content(lines: list[str]) -> str:
    summary = "\n".join(lines)
    if len(summary) > BROWSE_MAX_CHARS:
        summary = summary[:BROWSE_MAX_CHARS].rsplit("\n", 1)[0] + "\n...[truncated]"
    return summary


_BLOCK_BREAK = re.compile(
    r"<(?:/?(?:div|section|article|p|li|h[1-6]|tr|table|ul|ol|header|footer|nav|main|body|html)|br\s*/?)\s*/?>",
    re.IGNORECASE,
)
# Match href values that look like menu/food links
_MENU_HREF = re.compile(
    r"""href\s*=\s*["']([^"']*(?:menu|food|brunch|lunch|dinner|hours?|order)[^"']*)["']""",
    re.IGNORECASE,
)


def _discover_menu_paths(html: str, base_url: str) -> list[str]:
    """Pull menu-like paths from homepage HTML so we can try them."""
    paths: list[str] = []
    seen = set()
    for match in _MENU_HREF.finditer(html):
        href = match.group(1)
        if href.startswith("http") and not href.startswith(base_url.rstrip("/")):
            continue  # external link
        # Resolve relative paths
        if href.startswith("/"):
            full = base_url.rstrip("/") + href
        elif href.startswith("http"):
            full = href
        else:
            full = base_url.rstrip("/") + "/" + href.lstrip("/")
        if full not in seen and full != base_url:
            seen.add(full)
            paths.append(full)
    return paths[:5]  # don't go wild


def _extract_menu_lines(html: str) -> list[str]:
    """Crudely extract text lines that look like menu or food content from raw HTML.

    Restaurant sites use diverse platforms (WordPress, Wix, SpotHopper, React), so a
    full parser adds fragility. The heuristic: split on block-level tags, strip remaining
    markup, then keep lines that look like food headings or carry enough text.
    """
    # Split on block-level closing tags and breaks before stripping inline tags
    html = _BLOCK_BREAK.sub("\n", html)
    html = re.sub(r"<[^>]+>", "", html)
    html = re.sub(r"&[a-z]+;", " ", html, flags=re.IGNORECASE)
    html = re.sub(r"&#?\w+;", " ", html)
    html = re.sub(r"[ \t]+", " ", html)
    # Collapse repeated blank lines
    html = re.sub(r"\n{3,}", "\n\n", html)

    lines = [line.strip() for line in html.split("\n") if line.strip()]
    if len(lines) < 5:
        return []

    # Strip CSS/JS noise: lines that are mostly braces, semicolons, or style properties
    lines = [l for l in lines if not re.match(r"^[\s{};:\.\-/\*@\w\-]+:", l)]
    lines = [l for l in lines if not re.match(r"^[\s{};:\\\.\-\*/#@!\(\)\[\]\w]+\s*\{", l)]
    lines = [l for l in lines if not re.match(r"^[{};]+$", l) and not re.match(r"^\.\w+", l)]
    lines = [l for l in lines if "{" not in l and "}" not in l]
    # Drop lines that are just fragments of minified JS/CSS
    lines = [l for l in lines if not re.match(r"^\s*(?:window|document|function|var|let|const|return|if|for|while)\b", l)]
    lines = [l for l in lines if not re.match(r"^(?:/\*|/\*#|@import|@media|@font)", l)]
    lines = [l for l in lines if not re.match(r"^//#\s*sourceURL", l)]
    lines = [l for l in lines if not re.match(r'^\s*gtag\s*\(', l)]
    lines = [l for l in lines if not re.match(r'^};?\s*$', l)]
    lines = [l for l in lines if not re.match(r'^\s*div\.style', l)]
    lines = [l for l in lines if not re.match(r'^\s*(?:dispatchEvent|observer)', l)]
    lines = [l for l in lines if not re.match(r"^\[(?:row|col)", l)]
    lines = [l for l in lines if not re.match(r"^(?:badge|name|description|price|labels|discount|modifier)", l)]
    lines = [l for l in lines if not re.match(r"^\.\s", l)]
    lines = [l for l in lines if re.match(r"^\s*/\s*\d", l) is None]  # "/ 0px 1fr 0px"

    # Find where menu-like content starts
    start_idx = 0
    for i, line in enumerate(lines):
        if _MENU_SECTION_START.match(line):
            start_idx = i
            break

    relevant: list[str] = []
    in_menu = start_idx > 0  # if we found a menu heading, follow it; otherwise include all

    for i in range(start_idx, len(lines)):
        line = lines[i]
        if _FILLER_LINE.match(line):
            continue
        if len(line) < 3:
            continue

        # A heading-like line
        if _MENU_HEADING.match(line):
            relevant.append(line)
            in_menu = True
            continue

        if in_menu:
            # Keep lines that look like they carry information (have numbers/currency or reasonable length)
            if re.search(r"\$?\d+[\.\d]*", line) or len(line) > 15:
                relevant.append(line)

    return relevant


browse_website = StructuredTool.from_function(
    func=_browse_website,
    name="browse_website",
    description=(
        "Fetch a restaurant's website to find its menu, dietary options, hours, or pricing. "
        "Internally tries the homepage and common menu paths, strips boilerplate, and returns "
        "a compact summary of food-related content. Use this to verify cuisine type, dietary "
        "options, or menu variety when they are uncertain from search results alone. "
        "Pass the full website URL from a search result."
    ),
    parse_docstring=True,
)


def fetch_places(text_query: str, area: SearchArea, max_price_tier: int | None) -> list[dict]:
    headers = {
        "X-Goog-Api-Key": settings.google_places_api_key.get_secret_value(),
        "X-Goog-FieldMask": GOOGLE_FIELD_MASK,
        "Content-Type": "application/json",
    }
    # The area is a hard restriction, so the location stays out of the query text
    body = {"textQuery": text_query, "locationRestriction": area.viewport.to_google()}
    if max_price_tier:
        body["priceLevels"] = list(GOOGLE_PRICE_LEVELS[:max_price_tier])

    data = request_google("POST", f"{GOOGLE_PLACES_BASE_URL}/v1/places:searchText", headers=headers, json=body)
    return data.get("places", [])


def short_id(prefix: str, provider_id: str) -> str:
    # The model must copy ids into its answer; long random provider ids get miscopied.
    # A hash keeps the same place on the same short id across searches without shared state.
    digest = hashlib.sha1(provider_id.encode()).hexdigest()[:SHORT_ID_LENGTH]
    return f"{prefix}:{digest}"


def unresolved_location_text(location: str) -> str:
    return f"Could not find location '{location}'. Retry with a neighborhood or address plus the city."


def search_failed_text(error: GoogleApiError) -> str:
    return f"Search failed ({error}). Retry once or answer with what you have."


def apply_search_area(restaurants: list[Restaurant], area: SearchArea) -> list[Restaurant]:
    for restaurant in restaurants:
        if restaurant.coords:
            restaurant.distance_miles = round(distance_miles(area.location.center, restaurant.coords), 1)
    if area.within_miles is None:
        return restaurants
    # The search box's corners reach past the radius, so trim to the true circle
    return [r for r in restaurants if r.distance_miles is None or r.distance_miles <= area.within_miles]


def to_model_text(restaurants: list[Restaurant], area: SearchArea) -> str:
    if not restaurants:
        return f"{area.describe()}\nNo results. Try a broader query."
    # exclude_defaults also drops empty features/lacks, which would otherwise read as "known: none"
    rows = (r.model_dump_json(exclude_defaults=True, exclude=FRONTEND_ONLY_FIELDS) for r in restaurants)
    return "\n".join([area.describe(), *rows])


def normalize_google_results(places: list[dict], now_utc: datetime) -> list[Restaurant]:
    candidates = []
    for p in places:
        if p.get("businessStatus") in CLOSED_BUSINESS_STATUSES:
            continue
        loc = p.get("location") or {}
        coords = (
            (loc["latitude"], loc["longitude"])
            if "latitude" in loc and "longitude" in loc
            else None
        )
        features, lacks = google_attributes(p)
        candidates.append(Restaurant(
            id=short_id("gp", p.get("id")),
            provider_id=p.get("id"),
            name=(p.get("displayName") or {}).get("text"),
            address=p.get("shortFormattedAddress"),
            categories=[t for t in p.get("types", []) if t not in GENERIC_GOOGLE_TYPES],
            coords=coords,
            primary_type=(p.get("primaryTypeDisplayName") or {}).get("text"),
            rating=p.get("rating"),
            rating_count=p.get("userRatingCount"),
            price_tier=GOOGLE_PRICE_LEVEL_TO_TIER.get(p.get("priceLevel")),
            price_range=format_price_range(p.get("priceRange")),
            summary=google_summary(p),
            features=features,
            lacks=lacks,
            open_now=(p.get("currentOpeningHours") or {}).get("openNow"),
            today_hours=today_hours(p, now_utc),
            phone=p.get("nationalPhoneNumber"),
            website=p.get("websiteUri"),
            maps_url=p.get("googleMapsUri"),
        ))
    return candidates


def google_summary(place: dict) -> str | None:
    # Prefer review-based summaries: they describe the experience, editorial ones the concept
    candidates = [
        ((place.get("reviewSummary") or {}).get("text") or {}).get("text"),
        ((place.get("generativeSummary") or {}).get("overview") or {}).get("text"),
        (place.get("editorialSummary") or {}).get("text"),
    ]
    summary = next((text for text in candidates if text), None)
    if summary and len(summary) > SUMMARY_MAX_CHARS:
        summary = summary[:SUMMARY_MAX_CHARS].rstrip() + "..."
    return summary


def google_attributes(place: dict) -> tuple[list[str], list[str]]:
    features, lacks = [], []
    for field, label in GOOGLE_ATTRIBUTE_LABELS.items():
        if place.get(field) is True:
            features.append(label)
        elif place.get(field) is False:
            lacks.append(label)

    parking = place.get("parkingOptions")
    if parking:
        (features if any(parking.values()) else lacks).append("parking")
    return features, lacks
