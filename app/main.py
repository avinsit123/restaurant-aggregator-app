import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.agent.geocoding import geocoder
from app.agent.openrouter import OpenRouterSessionMiddleware, openrouter_extra_body
from app.agent.restaurant_agent import RestaurantAgent
from app.agent.tools import browse_website, search_google_places
from app.api.routes import router
from app.config import settings
from app.services.location_resolver import LocationResolver
from app.services.photo_service import PhotoService
from app.services.rate_limiter import RateLimiter
from app.services.result_assembler import ResultAssembler
from app.services.search_service import SearchService
from app.tracing import setup_tracing
from app.api.errors import register_error_handlers

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

OPENROUTER_BASE_URL ="https://openrouter.ai/api/v1"
MODEL_TIMEOUT_SECONDS = 60
# Cloud Run allows 10 concurrent requests per instance
DB_POOL_SIZE = 10


def build_model() -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.model,
        base_url=OPENROUTER_BASE_URL,
        api_key=settings.openrouter_api_key.get_secret_value(),
        temperature=0,
        timeout=MODEL_TIMEOUT_SECONDS,
        max_retries=2,
        extra_body=openrouter_extra_body(settings.model),
    )


def build_pool() -> ConnectionPool:
    # PostgresSaver needs autocommit and dict_row. prepare_threshold=0 is needed because
    # Neon's pooled connection runs through PgBouncer, which breaks prepared statements.
    # Neon suspends an idle database after about 5 minutes, which silently kills the pool's idle
    # connections. check tests a connection when it is handed out and replaces a dead one.
    return ConnectionPool(
        conninfo=settings.database_url.get_secret_value(),
        max_size=DB_POOL_SIZE,
        open=True,
        check=ConnectionPool.check_connection,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    )


def build_checkpointer(pool: ConnectionPool) -> PostgresSaver:
    # Types LangGraph may rebuild from a saved checkpoint; others will be blocked in a future version
    serde = JsonPlusSerializer(
        allowed_msgpack_modules=[("app.agent.models", name) for name in ("FinalAnswer", "RankedPick", "Restaurant")]
    )
    return PostgresSaver(pool, serde=serde)


@asynccontextmanager
async def lifespan(app: FastAPI):
    arize_api_key = settings.arize_api_key.get_secret_value() if settings.arize_api_key else None
    setup_tracing(settings.arize_space_id, arize_api_key)
    pool = build_pool()
    checkpointer = build_checkpointer(pool)
    checkpointer.setup()
    rate_limiter = RateLimiter(
        pool,
        visitor_daily=settings.visitor_daily_searches,
        site_daily=settings.site_daily_searches,
        site_monthly=settings.site_monthly_searches,
    )
    rate_limiter.setup()
    agent = RestaurantAgent(
        build_model(),
        [search_google_places, browse_website],
        checkpointer,
        model_middleware=[OpenRouterSessionMiddleware()],
    )
    app.state.search_service = SearchService(
        agent, LocationResolver(geocoder), ResultAssembler(), PhotoService(), rate_limiter
    )
    yield
    pool.close()


app = FastAPI(title="Restaurant Finder", lifespan=lifespan)
app.include_router(router)
# Mounted last so the API routes match first. static/ is the frontend build (npm --prefix frontend run build);
# check_dir=False lets the API start without it, in which case / returns 404
app.mount("/", StaticFiles(directory="static", html=True, check_dir=False))
register_error_handlers(app)
