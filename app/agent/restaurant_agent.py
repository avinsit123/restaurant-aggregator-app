import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware, ModelCallLimitMiddleware, ToolCallLimitMiddleware
from langchain.agents.structured_output import ProviderStrategy
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, ToolMessage
from langchain_core.tools import BaseTool
from langgraph.checkpoint.base import BaseCheckpointSaver

from app.agent.models import FinalAnswer, Restaurant
from app.config import settings

SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / "system_prompt.md").read_text()
USER_LOCATION_TAG_PATTERN = re.compile(r"</?\s*user_location\s*>", re.IGNORECASE)


class AgentIncompleteError(Exception):
    """The run ended without a FinalAnswer."""


@dataclass(frozen=True)
class AgentResult:
    answer: FinalAnswer
    # Short id -> Restaurant, from the whole thread
    candidates: dict[str, Restaurant]


class RestaurantAgent:
    def __init__(
        self,
        model: BaseChatModel,
        tools: list[BaseTool],
        checkpointer: BaseCheckpointSaver,
        model_middleware: Sequence[AgentMiddleware] = (),
    ):
        self._checkpointer = checkpointer
        self._graph = create_agent(
            model=model,
            tools=tools,
            system_prompt=SYSTEM_PROMPT,
            response_format=ProviderStrategy(FinalAnswer),
            middleware=[
                ModelCallLimitMiddleware(run_limit=settings.max_model_calls),
                ToolCallLimitMiddleware(tool_name="search_google_places", run_limit=settings.max_search_calls),
                ToolCallLimitMiddleware(tool_name="browse_website", run_limit=settings.max_browse_calls),
                *model_middleware,
            ],
            checkpointer=checkpointer,
        )

    def run(self, thread_id: UUID, text: str, user_location: str | None) -> AgentResult:
        # structured_response is saved with the thread, so reset it: a run that ends without
        # a new answer must not return the previous turn's
        state = {"messages": [("user", format_user_message(text, user_location))], "structured_response": None}
        result = self._graph.invoke(state, config=thread_config(thread_id))

        answer = result.get("structured_response")
        if answer is None:
            raise AgentIncompleteError(f"Thread {thread_id} ended without a final answer")
        return AgentResult(answer=answer, candidates=collect_candidates(result["messages"]))

    def thread_exists(self, thread_id: UUID) -> bool:
        return self._checkpointer.get_tuple(thread_config(thread_id)) is not None


def thread_config(thread_id: UUID) -> dict:
    return {"configurable": {"thread_id": str(thread_id)}}


def format_user_message(text: str, user_location: str | None) -> str:
    # Strip any tags the user typed so only the system-supplied location reaches the model
    text = USER_LOCATION_TAG_PATTERN.sub("", text)
    if user_location is None:
        return text
    return f"{text}\n\n<user_location>{user_location}</user_location>"


def collect_candidates(messages: list[BaseMessage]) -> dict[str, Restaurant]:
    # Artifacts of earlier turns come back from the checkpointer as plain dicts, so validate
    restaurants = (
        Restaurant.model_validate(artifact)
        for message in messages
        if isinstance(message, ToolMessage) and message.artifact
        for artifact in message.artifact
    )
    return {restaurant.id: restaurant for restaurant in restaurants}
