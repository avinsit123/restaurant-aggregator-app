from types import SimpleNamespace

from app.agent.models import FinalAnswer, RankedPick, Restaurant
from app.api.schemas import PhotoView
from app.services.result_assembler import ResultAssembler
from app.services.search_service import SearchService


class FakeAgent:
    def __init__(self, restaurants: list[Restaurant], picked_ids: list[str]):
        picks = [RankedPick(candidate_id=id, reason="Fits", matched=[], caveats=[]) for id in picked_ids]
        answer = FinalAnswer(status="ok", interpreted_query="dinner", assumptions=[], picks=picks, suggested_refinements=[])
        self._result = SimpleNamespace(answer=answer, candidates={r.id: r for r in restaurants})

    def run(self, *_):
        return self._result


class FakePhotoService:
    def __init__(self, photos: dict[str, PhotoView]):
        self._photos = photos
        self.requested: list[str] = []

    def find_photos(self, place_ids):
        self.requested = place_ids
        return self._photos


def test_photos_are_requested_only_for_picks_and_matched_to_their_restaurant():
    restaurants = [
        Restaurant(id="gp:a", provider_id="google-a", name="A"),
        Restaurant(id="gp:b", provider_id="google-b", name="B"),
        Restaurant(id="gp:c", provider_id="google-c", name="Not picked"),
    ]
    photo = PhotoView(url="https://lh3.example/b")
    photos = FakePhotoService({"google-b": photo})
    service = SearchService(
        FakeAgent(restaurants, ["gp:a", "gp:b"]),
        SimpleNamespace(resolve=lambda coords: None),
        ResultAssembler(),
        photos,
    )

    results = service.start("dinner", None).results

    assert photos.requested == ["google-a", "google-b"]
    assert [item.restaurant.photo for item in results] == [None, photo]
