import json

import httpx
import pytest

from app.generation.parsing import PlanParser
from app.llm.base import ChatMessage, LLMProviderError
from app.llm.factory import ConfigurationError, LLMSettings, create_provider
from app.llm.fake import FakeLLMProvider
from app.llm.http import AnthropicProvider, OpenAICompatibleProvider

pytestmark = pytest.mark.anyio

MESSAGES = [ChatMessage("system", "be brief"), ChatMessage("user", "hi")]


async def _plan_for(vocabulary, question: str):
    raw = await FakeLLMProvider(vocabulary).complete([ChatMessage("user", question)])
    outcome = PlanParser().parse(raw)
    assert outcome.ok and not outcome.repaired, outcome.error
    return outcome.plan


@pytest.mark.parametrize(
    ("question", "expected_types"),
    [
        ("Give me an overview", ["kpi", "kpi", "kpi", "kpi", "chart", "chart", "text"]),
        ("How did revenue evolve over time?", ["kpi", "chart", "text"]),
        ("Top 3 products by units", ["chart"]),
        ("Revenue share by channel", ["chart"]),
        ("Show a table by region", ["table"]),
        ("Let me explore with filters", ["text", "form"]),
    ],
)
async def test_fake_provider_routes_intents(vocabulary, question, expected_types) -> None:
    plan = await _plan_for(vocabulary, question)
    assert [block.type for block in plan.blocks] == expected_types


async def test_fake_provider_reads_metric_limit_and_filters(vocabulary) -> None:
    plan = await _plan_for(vocabulary, "Top 3 products by units sold in the North via Online")
    query = plan.blocks[0].query
    assert query.metric == "units" and query.limit == 3 and query.sort == "desc"
    assert {f.dimension: f.values for f in query.filters} == {
        "region": ["North"], "channel": ["Online"]
    }


async def test_fake_provider_is_deterministic(vocabulary) -> None:
    provider = FakeLLMProvider(vocabulary)
    message = [ChatMessage("user", "monthly trend of orders")]
    assert await provider.complete(message) == await provider.complete(message)


def _client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_openai_compatible_request_and_response() -> None:
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers.get("authorization")
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})

    provider = OpenAICompatibleProvider(_client(handler), model="m",
                                        base_url="http://llm/v1/", api_key="k")
    assert await provider.complete(MESSAGES) == "{}"
    assert seen["url"] == "http://llm/v1/chat/completions"
    assert seen["auth"] == "Bearer k"
    assert seen["body"]["response_format"] == {"type": "json_object"}
    assert seen["body"]["messages"][0] == {"role": "system", "content": "be brief"}


async def test_anthropic_moves_system_prompt_out_of_messages() -> None:
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["headers"] = request.headers
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"content": [{"type": "text", "text": "{\"a\":"},
                                                     {"type": "text", "text": "1}"}]})

    provider = AnthropicProvider(_client(handler), model="m", api_key="secret")
    assert await provider.complete(MESSAGES) == '{"a":1}'
    assert seen["body"]["system"] == "be brief"
    assert seen["body"]["messages"] == [{"role": "user", "content": "hi"}]
    assert seen["headers"]["x-api-key"] == "secret"
    assert seen["headers"]["anthropic-version"] == AnthropicProvider.API_VERSION


@pytest.mark.parametrize(
    "response",
    [httpx.Response(401, json={"error": "bad key"}), httpx.Response(200, json={"oops": 1})],
)
async def test_http_failures_become_provider_errors(response: httpx.Response) -> None:
    provider = OpenAICompatibleProvider(_client(lambda request: response), model="m",
                                        base_url="http://llm")
    with pytest.raises(LLMProviderError):
        await provider.complete(MESSAGES)


async def test_network_errors_become_provider_errors() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    provider = AnthropicProvider(_client(handler), model="m", api_key="k")
    with pytest.raises(LLMProviderError, match="request failed"):
        await provider.complete(MESSAGES)


def test_settings_from_environment() -> None:
    settings = LLMSettings.from_env({"LLM_PROVIDER": " Ollama ", "LLM_MODEL": "qwen2.5"})
    assert settings.provider == "ollama" and settings.model == "qwen2.5"
    assert LLMSettings.from_env({}).provider == "fake"


@pytest.mark.parametrize(
    ("provider", "name"),
    [("fake", "fake"), ("ollama", "ollama"), ("openai", "openai"), ("anthropic", "anthropic")],
)
def test_factory_builds_each_provider(vocabulary, provider: str, name: str) -> None:
    settings = LLMSettings(provider=provider, api_key="k")
    assert create_provider(settings, vocabulary).name == name


def test_factory_requires_a_key_for_hosted_providers(vocabulary) -> None:
    with pytest.raises(ConfigurationError, match="LLM_API_KEY"):
        create_provider(LLMSettings(provider="anthropic"), vocabulary)


def test_factory_rejects_unknown_provider(vocabulary) -> None:
    with pytest.raises(ConfigurationError, match="Unknown"):
        create_provider(LLMSettings(provider="parrot"), vocabulary)
