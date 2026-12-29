from typing import Literal

from pydantic import BaseModel, Field


class Restaurant(BaseModel):
    id: str | None = Field(default=None, description="Use this exact id in your picks")
    # Real Google id, for follow-up API calls; the model only sees the short `id`
    provider_id: str | None = None
    name: str | None = Field(default=None, description="The place's name")
    address: str | None = Field(default=None, description="Short street address")
    categories: list[str] = Field(default_factory=list, description="Google's place types")
    coords: tuple[float, float] | None = None
    primary_type: str | None = Field(
        default=None, description="Main kind of place, e.g. Ramen restaurant"
    )
    rating: float | None = Field(default=None, description="Average rating, 1-5")
    rating_count: int | None = Field(
        default=None,
        description="Number of ratings. 4.8 from 15 is weaker evidence than 4.5 from 2,000",
    )
    price_tier: int | None = Field(default=None, description="$ (inexpensive) to $$$$ (very expensive)")
    price_range: str | None = Field(
        default=None, description="Typical price per person; more precise than price_tier"
    )
    summary: str | None = Field(
        default=None, description="The place in reviewers' or editors' words; may be cited for vibe"
    )
    # Attributes the provider confirmed true / false; anything in neither list is unknown
    features: list[str] = Field(
        default_factory=list,
        description="Attributes the provider confirmed true. Anything in neither features nor lacks is unknown, not absent",
    )
    lacks: list[str] = Field(
        default_factory=list, description="Attributes the provider confirmed false"
    )
    open_now: bool | None = Field(
        default=None, description="true: open right now. false: closed right now"
    )
    today_hours: str | None = None
    phone: str | None = None
    website: str | None = None
    maps_url: str | None = None
    distance_miles: float | None = Field(
        default=None, description="Miles from the center of the searched area"
    )


class RankedPick(BaseModel):
    candidate_id: str = Field(description="Exact id from a search result, e.g. 'gp:a3f9c1'")
    reason: str = Field(
        description="One sentence citing the evidence (features, summary, rating) for why it fits"
    )
    matched: list[str] = Field(
        description="Only the user's own requirements proven by a confirmed feature, "
        "the summary, the category, the address, or a filter you applied. Not selling points."
    )
    caveats: list[str] = Field(
        description="User requirements that are unknown or only inferred, "
        "e.g. ['vegan options unconfirmed']"
    )


class FinalAnswer(BaseModel):
    status: Literal["ok", "needs_location"] = Field(
        description='"needs_location" only when the request names no place and there is no <user_location>; '
        "picks is then empty"
    )
    interpreted_query: str = Field(description="One line restating what the user wants")
    assumptions: list[str] = Field(
        description="Choices you made that the user did not state, e.g. 'any price'"
    )
    picks: list[RankedPick] = Field(description="At most 5, best first. Empty if nothing fits")
    suggested_refinements: list[str] = Field(
        description="At most 3 short follow-ups the user could send next, in the user's words, "
        "specific to this request and these picks"
    )
