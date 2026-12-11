import { useEffect, useMemo, useState, type FormEvent } from "react";
import type { DashboardApi } from "./api/client";
import { Dashboard } from "./components/Dashboard";
import { useDashboard } from "./components/useDashboard";
import type { GenerationMeta } from "./contract";
import type { RendererRegistry } from "./renderers";

interface Props {
  api: DashboardApi;
  registry: RendererRegistry;
  /** Asked on load, so a dashboard can be shared as a link (`?q=...`). */
  initialQuestion?: string;
}

function MetaBadge({ meta }: { meta: GenerationMeta }) {
  const notes = [
    `provider: ${meta.provider}`,
    `attempts: ${meta.attempts}`,
    meta.repaired ? "output repaired" : null,
    meta.fallback ? "fallback" : null,
  ].filter(Boolean);
  return <p className="meta">{notes.join(" · ")}</p>;
}

export function App({ api, registry, initialQuestion = "" }: Props) {
  const { state, ask, explore, current } = useDashboard(api);
  const [question, setQuestion] = useState(initialQuestion);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const actions = useMemo(() => ({ explore }), [explore]);

  useEffect(() => {
    api.suggestions().then(setSuggestions, () => setSuggestions([]));
  }, [api]);

  useEffect(() => {
    if (initialQuestion.trim()) void ask(initialQuestion.trim());
  }, [ask, initialQuestion]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (question.trim()) void ask(question.trim());
  };

  const choose = (suggestion: string) => {
    setQuestion(suggestion);
    void ask(suggestion);
  };

  return (
    <main className="app">
      <header>
        <h1>Generative UI Dashboards</h1>
        <p className="muted">Ask a question about the sales data; the answer is a dashboard.</p>
      </header>

      <form className="ask" onSubmit={submit}>
        <input
          aria-label="Question"
          placeholder="e.g. Top 5 products by revenue in the North"
          value={question}
          maxLength={500}
          onChange={(event) => setQuestion(event.target.value)}
        />
        <button type="submit" disabled={state.status === "loading" || !question.trim()}>
          {state.status === "loading" ? "Thinking…" : "Ask"}
        </button>
      </form>

      {suggestions.length > 0 && (
        <nav className="suggestions" aria-label="Suggestions">
          {suggestions.map((suggestion) => (
            <button key={suggestion} type="button" onClick={() => choose(suggestion)}>
              {suggestion}
            </button>
          ))}
        </nav>
      )}

      {state.status === "error" && (
        <p className="card error" role="alert">
          {state.message}
        </p>
      )}

      {current && (
        <div aria-busy={state.status === "loading"}>
          <MetaBadge meta={current.meta} />
          <Dashboard spec={current.spec} registry={registry} actions={actions} />
        </div>
      )}
    </main>
  );
}
