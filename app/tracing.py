import logging

from arize.otel import register
from openinference.instrumentation.langchain import LangChainInstrumentor

logger = logging.getLogger(__name__)

PROJECT_NAME = "restaurant-finder"


def setup_tracing(space_id: str | None, api_key: str | None) -> None:
    """Send LangChain/LangGraph traces to Arize AX. A no-op unless both the space id and API key are set."""
    if not (space_id and api_key):
        logger.info("Tracing disabled: ARIZE_SPACE_ID and ARIZE_API_KEY are not both set")
        return
    # batch=True exports spans in the background so tracing never blocks a request
    tracer_provider = register(
        space_id=space_id,
        api_key=api_key,
        project_name=PROJECT_NAME,
        batch=True,
        set_global_tracer_provider=False,
        verbose=False,
    )
    # LangGraph copies thread_id from the run config into run metadata, which the instrumentor
    # records as the session id, so every turn of a conversation groups under one session
    LangChainInstrumentor().instrument(tracer_provider=tracer_provider)
    logger.info("Tracing enabled: exporting to Arize project %s", PROJECT_NAME)
