import json

import pytest

from app.data.engine import QueryEngine
from app.generation.hydration import PlanHydrator
from app.generation.parsing import PlanParser
from app.generation.prompt import PromptBuilder
from app.generation.service import ExploreService, UiGenerationService
from app.llm.base import LLMProviderError
from app.schemas.api import ExploreRequest
from app.schemas.spec import ChartBlock, FormBlock, KpiBlock, TableBlock, TextBlock
from tests.doubles import ScriptedProvider

pytestmark = pytest.mark.anyio

KPI_PLAN = json.dumps(
    {"title": "Revenue", "blocks": [{"type": "kpi", "label": "Revenue",
                                     "query": {"metric": "revenue"}}]}
)


def _service(engine: QueryEngine, provider: ScriptedProvider) -> UiGenerationService:
    return UiGenerationService(provider, PromptBuilder(engine), PlanParser(),
                               PlanHydrator(engine))


async def test_valid_plan_is_hydrated_with_real_numbers(engine: QueryEngine) -> None:
    response = await _service(engine, ScriptedProvider(KPI_PLAN)).ask("revenue?")
    block = response.spec.blocks[0]
    assert isinstance(block, KpiBlock)
    assert block.value > 0 and block.format == "currency"
    assert response.meta.attempts == 1 and not response.meta.fallback


async def test_invalid_answer_is_retried_with_the_validation_error(engine: QueryEngine) -> None:
    bad = json.dumps({"title": "T", "blocks": [{"type": "kpi", "label": "X",
                                                "query": {"metric": "profit"}}]})
    provider = ScriptedProvider(bad, KPI_PLAN)
    response = await _service(engine, provider).ask("revenue?")
    assert response.meta.attempts == 2
    correction = provider.calls[1][-1].content
    assert "blocks.0.kpi.query.metric" in correction
    assert provider.calls[1][-2].content == bad


async def test_unknown_data_is_fed_back_to_the_model(engine: QueryEngine) -> None:
    mars = json.dumps({"title": "T", "blocks": [{"type": "kpi", "label": "X", "query": {
        "metric": "revenue", "filters": [{"dimension": "region", "values": ["Mars"]}]}}]})
    provider = ScriptedProvider(mars, KPI_PLAN)
    response = await _service(engine, provider).ask("revenue on Mars?")
    assert response.meta.attempts == 2
    assert "Mars" in provider.calls[1][-1].content


async def test_gives_up_with_a_text_block_after_max_attempts(engine: QueryEngine) -> None:
    provider = ScriptedProvider("nope", "still nope", "no")
    response = await _service(engine, provider).ask("?")
    assert response.meta.fallback and response.meta.attempts == 3
    assert isinstance(response.spec.blocks[0], TextBlock)


async def test_provider_failure_degrades_gracefully(engine: QueryEngine) -> None:
    provider = ScriptedProvider(LLMProviderError("timeout"))
    response = await _service(engine, provider).ask("?")
    assert response.meta.fallback
    block = response.spec.blocks[0]
    assert isinstance(block, TextBlock) and "timeout" in block.content


async def test_repaired_flag_is_reported(engine: QueryEngine) -> None:
    response = await _service(engine, ScriptedProvider(f"```json\n{KPI_PLAN}\n```")).ask("?")
    assert response.meta.repaired and not response.meta.fallback


def test_system_prompt_carries_schema_and_vocabulary(engine: QueryEngine) -> None:
    prompt = PromptBuilder(engine).system_prompt
    assert '"discriminator"' in prompt
    assert "North" in prompt and "Laptop Pro" in prompt


def test_explore_builds_a_filtered_chart(engine: QueryEngine) -> None:
    request = ExploreRequest(metric="units", group_by="region", channel="Online", region="all")
    response = ExploreService(PlanHydrator(engine)).explore(request)
    chart = response.spec.blocks[0]
    assert isinstance(chart, ChartBlock)
    assert chart.chart_type == "bar" and chart.y_label == "Units sold"
    assert response.spec.title == "Units sold by region"
    assert "channel = Online" in response.spec.blocks[1].content  # type: ignore[union-attr]


def test_explore_can_return_a_table(engine: QueryEngine) -> None:
    response = ExploreService(PlanHydrator(engine)).explore(ExploreRequest(view="table"))
    table = response.spec.blocks[0]
    assert isinstance(table, TableBlock)
    assert [c.key for c in table.columns][0] == "month"
    assert len(table.rows) == 12


def test_form_options_come_from_the_data_layer(engine: QueryEngine) -> None:
    plan = {"title": "F", "blocks": [{"type": "form", "title": "Explore",
                                      "fields": [{"name": "region", "label": "Region"}]}]}
    outcome = PlanParser().parse(json.dumps(plan))
    assert outcome.plan is not None
    form = PlanHydrator(engine).hydrate(outcome.plan).blocks[0]
    assert isinstance(form, FormBlock)
    assert [o.value for o in form.fields[0].options] == ["all", "North", "South", "East", "West"]
