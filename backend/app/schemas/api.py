"""HTTP request and response contracts."""

from pydantic import Field

from app.schemas.base import ALL, Dimension, Metric, ResultView, StrictModel
from app.schemas.spec import UiSpec


class AskRequest(StrictModel):
    question: str = Field(min_length=1, max_length=500)


class ExploreRequest(StrictModel):
    """Submission of an interactive form block; keys match ``ExploreField``."""

    metric: Metric = "revenue"
    group_by: Dimension = "month"
    region: str = Field(default=ALL, max_length=60)
    category: str = Field(default=ALL, max_length=60)
    channel: str = Field(default=ALL, max_length=60)
    view: ResultView = "chart"


class GenerationMeta(StrictModel):
    provider: str
    attempts: int
    repaired: bool
    fallback: bool


class AskResponse(StrictModel):
    spec: UiSpec
    meta: GenerationMeta


class Suggestions(StrictModel):
    questions: list[str]
