from collections.abc import Callable

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse


def openrouter_extra_body(model: str) -> dict:
    # Automatic prompt caching, for models that cache at a marker (Claude): each call in the agent
    # loop resends the whole conversation, so the breakpoint moves to the last message and the next
    # call reads it back. Models that cache implicitly ignore it.
    extra_body: dict = {"cache_control": {"type": "ephemeral"}}
    if model.startswith("anthropic/"):
        # OpenRouter serves Claude on Vertex through Google's global endpoint, which spreads calls
        # across regions with separate caches, so calls there miss even within one session
        extra_body["provider"] = {"ignore": ["google-vertex"]}
    return extra_body


class OpenRouterSessionMiddleware(AgentMiddleware):
    """Sends the conversation's thread id as OpenRouter's session_id.

    A prompt cache lives at one provider. With a session_id, OpenRouter keeps every call of the
    conversation on the provider that served the first one, whatever the model, so later calls
    in the agent loop and later refinements can read the cache.
    """

    def wrap_model_call(
        self, request: ModelRequest, handler: Callable[[ModelRequest], ModelResponse]
    ) -> ModelResponse:
        execution_info = request.runtime.execution_info if request.runtime else None
        thread_id = execution_info.thread_id if execution_info else None
        if thread_id is None:
            return handler(request)
        # A per-call extra_body replaces the model's own, so keep what the model already sends
        extra_body = {**(getattr(request.model, "extra_body", None) or {}), "session_id": thread_id}
        return handler(request.override(model_settings={**request.model_settings, "extra_body": extra_body}))
