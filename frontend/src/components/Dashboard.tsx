import type { UiSpec } from "../contract";
import type { DashboardActions, RendererRegistry } from "../renderers";
import { BlockErrorBoundary } from "./BlockErrorBoundary";

interface Props {
  spec: UiSpec;
  registry: RendererRegistry;
  actions: DashboardActions;
}

export function Dashboard({ spec, registry, actions }: Props) {
  return (
    <article className="dashboard" aria-label={spec.title}>
      <h2>{spec.title}</h2>
      <div className="dashboard-grid">
        {spec.blocks.map((block, index) => (
          <div key={`${spec.title}-${index}`} className={`slot slot-${block.type}`}>
            <BlockErrorBoundary blockType={block.type}>{registry.render(block, actions)}</BlockErrorBoundary>
          </div>
        ))}
      </div>
    </article>
  );
}
