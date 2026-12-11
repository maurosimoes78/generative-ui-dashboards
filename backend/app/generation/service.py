"""Application services: answer a question, or run an explore-form submission."""

from dataclasses import dataclass

from app.data.engine import QueryError
from app.data.metrics import DIMENSION_LABELS, METRICS
from app.generation.hydration import PlanHydrator
from app.generation.parsing import PlanParser
from app.generation.prompt import PromptBuilder
from app.llm.base import LLMProvider, LLMProviderError
from app.schemas.api import AskResponse, ExploreRequest, GenerationMeta
from app.schemas.base import ALL, ChartType, FilterDimension
from app.schemas.plan import ChartPlan, TablePlan, TextPlan, UiPlan
from app.schemas.query import Filter, SalesQuery
from app.schemas.spec import TextBlock, UiSpec

_FILTER_FIELDS: tuple[FilterDimension, ...] = ("region", "category", "channel")


@dataclass(frozen=True, slots=True)
class GenerationSettings:
    max_attempts: int = 3


class UiGenerationService:
    """Asks the LLM for a plan, validates and repairs it, retries with the error
    message when it is still invalid, and degrades to a text block as a last resort."""

    def __init__(
        self,
        provider: LLMProvider,
        prompts: PromptBuilder,
        parser: PlanParser,
        hydrator: PlanHydrator,
        settings: GenerationSettings = GenerationSettings(),
    ) -> None:
        self._provider = provider
        self._prompts = prompts
        self._parser = parser
        self._hydrator = hydrator
        self._settings = settings

    async def ask(self, question: str) -> AskResponse:
        messages = self._prompts.initial(question)
        repaired = False
        error = "No attempt was made."
        for attempt in range(1, self._settings.max_attempts + 1):
            try:
                raw = await self._provider.complete(messages)
            except LLMProviderError as exc:
                return self._fallback(f"The assistant is unavailable: {exc}", attempt)
            outcome = self._parser.parse(raw)
            repaired = repaired or outcome.repaired
            if outcome.plan is not None:
                try:
                    spec = self._hydrator.hydrate(outcome.plan)
                    return AskResponse(spec=spec, meta=self._meta(attempt, repaired))
                except QueryError as exc:
                    error = f"The plan refers to unknown data: {exc}"
            else:
                error = outcome.error or "Invalid response."
            messages = self._prompts.correction(messages, raw, error)
        return self._fallback(
            f"Sorry, I could not build a valid dashboard for this question. {error}",
            self._settings.max_attempts,
        )

    def _meta(self, attempts: int, repaired: bool, fallback: bool = False) -> GenerationMeta:
        return GenerationMeta(
            provider=self._provider.name, attempts=attempts, repaired=repaired, fallback=fallback
        )

    def _fallback(self, message: str, attempts: int) -> AskResponse:
        spec = UiSpec(title="No dashboard", blocks=[TextBlock(content=message)])
        return AskResponse(spec=spec, meta=self._meta(attempts, False, fallback=True))


class ExploreService:
    """Turns an explore-form submission into a validated query, without the LLM."""

    def __init__(self, hydrator: PlanHydrator) -> None:
        self._hydrator = hydrator

    def explore(self, request: ExploreRequest) -> AskResponse:
        filters = [
            Filter(dimension=name, values=[value])
            for name in _FILTER_FIELDS
            if (value := getattr(request, name)) != ALL
        ]
        query = SalesQuery(metric=request.metric, group_by=request.group_by, filters=filters)
        title = self._title(query)
        block = (
            ChartPlan(title=title, chart_type=self._chart_type(query), query=query)
            if request.view == "chart"
            else TablePlan(title=title, query=query)
        )
        plan = UiPlan(title=title, blocks=[block, TextPlan(content=self._describe(filters))])
        spec = self._hydrator.hydrate(plan)
        return AskResponse(
            spec=spec,
            meta=GenerationMeta(provider="explore", attempts=1, repaired=False, fallback=False),
        )

    @staticmethod
    def _chart_type(query: SalesQuery) -> ChartType:
        return "line" if query.group_by == "month" else "bar"

    @staticmethod
    def _title(query: SalesQuery) -> str:
        return f"{METRICS[query.metric].label} by {DIMENSION_LABELS[query.group_by].lower()}"

    @staticmethod
    def _describe(filters: list[Filter]) -> str:
        if not filters:
            return "Showing all sales."
        parts = ", ".join(f"{f.dimension} = {f.values[0]}" for f in filters)
        return f"Filtered by {parts}."
