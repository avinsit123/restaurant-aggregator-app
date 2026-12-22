from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.agent.models import FinalAnswer, RankedPick, Restaurant
from app.api.schemas import RestaurantView
from app.services.result_assembler import ResultAssembler


def assemble_view(restaurant: Restaurant) -> RestaurantView:
    pick = RankedPick(candidate_id=restaurant.id, reason="Fits", matched=[], caveats=[])
    answer = FinalAnswer(status="ok", interpreted_query="dinner", assumptions=[], picks=[pick])
    result = SimpleNamespace(answer=answer, candidates={restaurant.id: restaurant})
    return ResultAssembler().assemble(uuid4(), result, None).results[0].restaurant


@pytest.mark.parametrize(
    ("features", "lacks", "expected"),
    [
        (["reservations"], [], True),
        ([], ["reservations"], False),
        (["outdoor seating"], ["live music"], None),
    ],
)
def test_reservable_keeps_yes_no_and_unknown_apart(features, lacks, expected):
    restaurant = Restaurant(id="gp:aaa111", name="Hestia", features=features, lacks=lacks)

    assert assemble_view(restaurant).reservable is expected
