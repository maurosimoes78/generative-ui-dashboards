import json

import pytest

from app.generation.parsing import (
    ExtractOutermostObject,
    PlanParser,
    RemoveTrailingCommas,
    StripCodeFences,
)

VALID = {
    "title": "Overview",
    "blocks": [{"type": "text", "content": "Hello"}],
}


def test_valid_json_is_accepted_without_repair() -> None:
    outcome = PlanParser().parse(json.dumps(VALID))
    assert outcome.ok
    assert not outcome.repaired
    assert outcome.plan is not None and outcome.plan.title == "Overview"


@pytest.mark.parametrize(
    "raw",
    [
        f"```json\n{json.dumps(VALID)}\n```",
        f"Sure! Here is your dashboard:\n{json.dumps(VALID)}\nEnjoy.",
        '{"title": "Overview", "blocks": [{"type": "text", "content": "Hello",},],}',
    ],
)
def test_common_llm_formatting_mistakes_are_repaired(raw: str) -> None:
    outcome = PlanParser().parse(raw)
    assert outcome.ok
    assert outcome.repaired


def test_bare_block_list_is_wrapped_in_a_plan() -> None:
    outcome = PlanParser().parse(json.dumps(VALID["blocks"]))
    assert outcome.ok and outcome.repaired
    assert outcome.plan is not None and outcome.plan.title == "Dashboard"


def test_undecodable_text_reports_json_error() -> None:
    outcome = PlanParser().parse("I cannot help with that.")
    assert not outcome.ok
    assert outcome.error == "The response is not valid JSON."


def test_schema_errors_point_to_the_offending_field() -> None:
    bad = {"title": "T", "blocks": [{"type": "chart", "title": "C", "chart_type": "radar",
                                     "query": {"metric": "revenue", "group_by": "month"}}]}
    outcome = PlanParser().parse(json.dumps(bad))
    assert not outcome.ok
    assert outcome.error is not None
    assert "blocks.0.chart.chart_type" in outcome.error


def test_unknown_block_type_is_rejected() -> None:
    outcome = PlanParser().parse(json.dumps({"title": "T", "blocks": [{"type": "video"}]}))
    assert not outcome.ok


def test_repair_steps_individually() -> None:
    assert StripCodeFences().apply("```\n{}\n```").strip() == "{}"
    assert ExtractOutermostObject().apply("x {\"a\": 1} y") == '{"a": 1}'
    assert ExtractOutermostObject().apply("no json here") == "no json here"
    assert RemoveTrailingCommas().apply("[1, 2, ]") == "[1, 2]"
