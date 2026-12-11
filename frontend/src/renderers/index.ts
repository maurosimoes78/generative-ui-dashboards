import { ChartRenderer } from "./ChartRenderer";
import { FormRenderer } from "./FormRenderer";
import { KpiRenderer } from "./KpiRenderer";
import { RendererRegistry } from "./registry";
import { TableRenderer } from "./TableRenderer";
import { TextRenderer } from "./TextRenderer";

export { RendererRegistry } from "./registry";
export type { DashboardActions, Renderer, RendererProps } from "./registry";

/** Factory for the registry with every built-in renderer. */
export function createDefaultRegistry(): RendererRegistry {
  return new RendererRegistry({
    text: TextRenderer,
    kpi: KpiRenderer,
    chart: ChartRenderer,
    table: TableRenderer,
    form: FormRenderer,
  });
}
