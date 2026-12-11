import { formatValue } from "../format";
import type { RendererProps } from "./registry";

export function KpiRenderer({ block }: RendererProps<"kpi">) {
  return (
    <section className="card kpi" aria-label={block.label}>
      <span className="kpi-label">{block.label}</span>
      <strong className="kpi-value">{formatValue(block.value, block.format)}</strong>
    </section>
  );
}
