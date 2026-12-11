"""Composition root: the only place where concrete classes are wired together."""

import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.data.engine import QueryEngine, QueryError
from app.data.repository import InMemorySalesRepository, SalesRepository
from app.generation.hydration import PlanHydrator
from app.generation.parsing import PlanParser
from app.generation.prompt import PromptBuilder
from app.generation.service import ExploreService, GenerationSettings, UiGenerationService
from app.llm.base import LLMProvider
from app.llm.factory import LLMSettings, create_provider
from app.llm.fake import Vocabulary


def vocabulary_of(repository: SalesRepository) -> Vocabulary:
    return {dim: repository.vocabulary(dim) for dim in ("region", "category", "product",
                                                         "channel")}


async def _query_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


def create_app(
    repository: SalesRepository | None = None,
    provider: LLMProvider | None = None,
    settings: GenerationSettings | None = None,
) -> FastAPI:
    repository = repository or InMemorySalesRepository()
    engine = QueryEngine(repository)
    provider = provider or create_provider(LLMSettings.from_env(), vocabulary_of(repository))
    hydrator = PlanHydrator(engine)

    app = FastAPI(title="Generative UI Dashboards", version="0.1.0")
    app.state.provider_name = provider.name
    app.state.generation_service = UiGenerationService(
        provider, PromptBuilder(engine), PlanParser(), hydrator,
        settings or GenerationSettings(),
    )
    app.state.explore_service = ExploreService(hydrator)
    app.include_router(router)
    app.add_exception_handler(QueryError, _query_error_handler)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(","),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    return app
