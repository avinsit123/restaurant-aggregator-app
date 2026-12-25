from uuid import UUID


class SearchNotFoundError(Exception):
    """No saved thread exists for this search_id."""

    def __init__(self, search_id: UUID):
        super().__init__(f"No search with id {search_id}")
        self.search_id = search_id


class RateLimitError(Exception):
    """A visitor or the whole site has no searches left. The message is written for the visitor."""
