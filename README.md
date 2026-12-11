# Generative UI Dashboards

[![CI](https://github.com/maurosimoes78/generative-ui-dashboards/actions/workflows/ci.yml/badge.svg)](https://github.com/maurosimoes78/generative-ui-dashboards/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Ask a question about sales data and get a **dashboard** back instead of a paragraph.

I built this project to explore *generative UI*: the language model does not answer
with prose, it answers with a **typed JSON structure** (charts, filterable tables,
interactive forms, KPI tiles and text) that a React app renders on the fly. Everything is
strongly typed end to end: the Pydantic models are the single source of truth, and the
JSON Schema and the TypeScript/Zod types used by the frontend are generated from them.

![Sales overview](docs/overview.png)

## What the demo does

Type a question (or click one of the suggestions) and the assistant picks the right
visual for it:

| Question | Answer |
|---|---|
| "Give me an overview of sales" | four KPI tiles, a monthly line chart, a bar chart by region |
| "How did revenue evolve over time in the North?" | KPI + line chart, filtered to the North region |
| "Top 5 products by units sold" | ranked bar chart, limited to five products |
| "What is the revenue share by channel?" | donut chart, folding anything past eight slices into "Other" |
| "Show a table of sales by region" | sortable table with a free-text row filter |
| "Let me explore the data with filters" | an interactive form; submitting it renders a new chart or table |

| Share of a whole | Interactive form |
|---|---|
| ![Donut chart](docs/share.png) | ![Explore form](docs/explore.png) |

It runs **without any API key**: the default provider is a deterministic, keyword-driven
fake that returns exactly the kind of JSON a real model is asked for. Point it to OpenAI,
Anthropic, Ollama or any OpenAI-compatible server with two environment variables.

Every dashboard can be shared as a link: `http://localhost:5173/?q=Top%205%20products`.

## How it works

```mermaid
flowchart LR
    Q[Question] --> P[PromptBuilder<br/>schema + vocabulary]
    P --> L{LLMProvider<br/>Strategy}
    L -->|raw text| R[PlanParser<br/>repair + validate]
    R -->|invalid: error fed back| L
    R -->|UiPlan| H[PlanHydrator<br/>Registry of hydrators]
    H -->|declarative queries| E[QueryEngine<br/>safe data layer]
    H -->|UiSpec| API[FastAPI]
    API -->|JSON| Z[Zod validation]
    Z --> RR[RendererRegistry]
    RR --> UI[Charts, tables, forms, KPIs, text]
```

1. **Plan, not numbers.** The model returns a `UiPlan`. Data-bearing blocks (KPI, chart,
   table) carry a *declarative query* (`metric`, `group_by`, `filters`, `sort`, `limit`)
   instead of figures, so the model cannot invent numbers.
2. **Repair, then retry.** `PlanParser` fixes the usual formatting slips locally
   (Markdown fences, prose around the JSON, trailing commas, a bare list of blocks). If
   the result still fails Pydantic validation, the precise error list
   (`blocks.0.chart.chart_type: Input should be 'bar', 'line' or 'pie'`) is sent back to
   the model for another attempt. After the last attempt the API degrades to a text block
   instead of failing, and the response metadata says how many attempts were needed and
   whether the output was repaired.
3. **Safe data layer.** Queries are Pydantic models with closed vocabularies and bounded
   limits. The `QueryEngine` executes them against a read-only `SalesRepository`; nothing
   the model writes is ever interpreted as code or SQL. Filter values are checked against
   the known values, and an unknown one ("region Mars") is reported back to the model.
4. **Hydration.** Each plan block is turned into a render-ready `UiSpec` block by its own
   hydrator. Form fields are filled with the options the data layer actually accepts.
5. **Typed rendering.** The React app validates every response with the generated Zod
   schemas and resolves a component per block type through a registry. A failing renderer
   is isolated by an error boundary, so one broken block never blanks the dashboard.

### Design patterns

The code follows SOLID, and the Gang of Four patterns are named where they appear:

| Pattern | Where |
|---|---|
| **Strategy** | `LLMProvider` implementations; `MetricDefinition` per metric; `BlockHydrator` per block type; `TextRepair` steps; chart bodies per `chart_type` in `ChartRenderer` |
| **Adapter** | `OpenAICompatibleProvider`, `AnthropicProvider`, `InMemorySalesRepository`, `HttpDashboardApi` |
| **Template Method** | `HttpChatProvider.complete()` owns the HTTP cycle and error mapping; subclasses build the request and extract the text |
| **Factory Method** | `create_provider()` builds the provider from `LLM_PROVIDER`; `createDefaultRegistry()` on the frontend |
| **Chain of Responsibility** | the fake provider's intent rules; the JSON Schema node handlers in the Zod generator |
| **Composite** | `CompositeRepair` runs a sequence of repairs as one |
| **Registry** | `PlanHydrator` (backend) and `RendererRegistry` (frontend), both keyed by the `type` discriminator |
| **Repository** | `SalesRepository` port with an in-memory adapter |

Concrete classes are wired in one composition root on each side: `app/main.py`
(`create_app`) and `frontend/src/main.tsx`.

## Type safety end to end

```
backend/app/schemas/*.py  ──python -m app.codegen──►  schema/contract.schema.json
        (Pydantic)                                    frontend/src/generated/contract.ts (Zod + types)
```

* The block union is a **discriminated union** on `type`, both in Pydantic and in Zod
  (`z.discriminatedUnion`), so TypeScript narrows each block to its exact shape.
* Models forbid unknown keys (`extra="forbid"` → `.strict()`), and bounds such as
  `max_length` or `le` become `.max()` in Zod.
* The generator only supports the JSON Schema subset the contract uses and fails loudly
  on anything else, so it can never produce a looser type than the backend enforces.
* A test (and a CI step) fails when the committed generated files are out of date.
* The frontend's `RendererCatalog` is a mapped type over the block types: adding a block
  type to the models without a renderer is a compile error.

## Getting started

Requirements: Python 3.11+ and Node.js 22+.

```bash
# Backend (http://localhost:8000)
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn app.main:create_app --factory --reload

# Frontend (http://localhost:5173, proxies /api to the backend)
cd frontend
npm install
npm run dev
```

### Using a real LLM

The provider is chosen with environment variables (see `backend/.env.example`):

| `LLM_PROVIDER` | Default model | Notes |
|---|---|---|
| `fake` (default) | — | Deterministic, no key, used by the tests |
| `openai` | `gpt-4o-mini` | Any OpenAI-compatible API; set `LLM_BASE_URL` for others (vLLM, LM Studio, Groq…) |
| `anthropic` | `claude-sonnet-5-5` | Messages API |
| `ollama` | `llama3.1` | Local server at `http://localhost:11434/v1`, no key needed |

```bash
export LLM_PROVIDER=anthropic
export LLM_API_KEY=...            # never commit keys; the repository ignores .env files
export LLM_MODEL=...              # optional override
uvicorn app.main:create_app --factory
```

## API

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/ask` | `{"question": "..."}` → `{"spec": UiSpec, "meta": {...}}` |
| `POST` | `/api/explore` | Form submission (`metric`, `group_by`, `region`, `category`, `channel`, `view`); no LLM involved |
| `GET` | `/api/schema` | JSON Schema of `UiSpec` |
| `GET` | `/api/suggestions` | Example questions |
| `GET` | `/api/health` | Status and active provider |

Interactive documentation is served by FastAPI at `/docs`.

## Tests

```bash
cd backend && pytest                    # data layer, parser/repair, retries, providers, API, codegen
cd backend && python -m app.codegen --check
cd frontend && npm test                 # client validation, renderers, registry, app flow
cd frontend && npm run typecheck && npm run build
```

The backend tests drive the generation service with a scripted provider to prove the
repair and retry paths (invalid schema, unknown data, unparseable text, provider outage),
and the HTTP adapters are exercised against `httpx.MockTransport`. CI runs everything on
every push and pull request.

## Project layout

```
backend/
  app/
    schemas/     Pydantic models: plan (LLM output), spec (frontend input), queries, API
    data/        sample dataset, repository, metric catalog, query engine
    llm/         provider port, fake provider, HTTP adapters, factory
    generation/  prompt builder, parser/repair, hydration, services
    codegen/     JSON Schema → Zod/TypeScript generator
    api/         FastAPI routes
    main.py      composition root
  tests/
frontend/
  src/
    generated/   contract.ts (generated, do not edit)
    api/         validated HTTP client
    renderers/   one renderer per block type + registry
    components/  dashboard, error boundary, state hook
schema/          contract.schema.json (generated)
```

## The sample data

One year (2025) of orders for a small electronics store: four regions, three channels,
four categories and ten products, generated from a fixed seed so every run shows the same
numbers. The repository is an interface, so swapping in a CSV file or a database only
needs a new adapter.

## License

[MIT](LICENSE) © Mauro Simoes
