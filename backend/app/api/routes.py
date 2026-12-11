"""HTTP routes. They only translate HTTP to service calls; no business logic here."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request

from app.generation.service import ExploreService, UiGenerationService
from app.schemas.api import AskRequest, AskResponse, ExploreRequest, Suggestions
from app.schemas.spec import UiSpec

SUGGESTIONS = [
    "Give me an overview of sales",
    "How did revenue evolve over time in the North?",
    "Top 5 products by units sold",
    "What is the revenue share by channel?",
    "Show a table of sales by region",
    "Let me explore the data with filters",
]

router = APIRouter(prefix="/api")


def get_generation_service(request: Request) -> UiGenerationService:
    return request.app.state.generation_service


def get_explore_service(request: Request) -> ExploreService:
    return request.app.state.explore_service


GenerationDep = Annotated[UiGenerationService, Depends(get_generation_service)]
ExploreDep = Annotated[ExploreService, Depends(get_explore_service)]


@router.get("/health")
async def health(request: Request) -> dict[str, str]:
    return {"status": "ok", "provider": request.app.state.provider_name}


@router.get("/schema")
async def schema() -> dict[str, Any]:
    return UiSpec.model_json_schema()


@router.get("/suggestions")
async def suggestions() -> Suggestions:
    return Suggestions(questions=SUGGESTIONS)


@router.post("/ask")
async def ask(body: AskRequest, service: GenerationDep) -> AskResponse:
    return await service.ask(body.question)


@router.post("/explore")
async def explore(body: ExploreRequest, service: ExploreDep) -> AskResponse:
    return service.explore(body)
