import type { ReactElement } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ChartBlock, ChartPoint } from "../contract";
import { formatTick, formatValue } from "../format";
import type { RendererProps } from "./registry";

/** Categorical slots, in fixed order; values live in CSS so dark mode can restep them. */
const SERIES = Array.from({ length: 8 }, (_, i) => `var(--series-${i + 1})`);
const MAX_SLICES = SERIES.length;
const MARGIN = { top: 8, right: 16, bottom: 0, left: 0 };

/** Pies beyond eight slices fold the tail into "Other" instead of inventing hues. */
export function foldSlices(points: ChartPoint[], max = MAX_SLICES): ChartPoint[] {
  if (points.length <= max) return points;
  const head = points.slice(0, max - 1);
  const rest = points.slice(max - 1).reduce((sum, point) => sum + point.value, 0);
  return [...head, { label: "Other", value: rest }];
}

type ChartBody = (block: ChartBlock) => ReactElement;

const axes = (block: ChartBlock) => [
  <CartesianGrid key="grid" stroke="var(--grid)" vertical={false} />,
  <XAxis key="x" dataKey="label" stroke="var(--text-secondary)" tickLine={false} />,
  <YAxis
    key="y"
    stroke="var(--text-secondary)"
    tickLine={false}
    axisLine={false}
    width={64}
    tickFormatter={(value: number) => formatTick(value, block.format)}
  />,
  <Tooltip key="tooltip" formatter={(value) => [formatValue(Number(value), block.format), block.y_label]} />,
];

/** Strategy per chart type, looked up by `chart_type`. */
const BODIES: Record<ChartBlock["chart_type"], ChartBody> = {
  bar: (block) => (
    <BarChart data={block.points} margin={MARGIN}>
      {axes(block)}
      <Bar dataKey="value" name={block.y_label} fill={SERIES[0]} radius={[4, 4, 0, 0]} maxBarSize={56} />
    </BarChart>
  ),
  line: (block) => (
    <LineChart data={block.points} margin={MARGIN}>
      {axes(block)}
      <Line
        dataKey="value"
        name={block.y_label}
        stroke={SERIES[0]}
        strokeWidth={2}
        dot={{ r: 4 }}
        activeDot={{ r: 6 }}
      />
    </LineChart>
  ),
  pie: (block) => {
    const slices = foldSlices(block.points);
    return (
      <PieChart>
        <Pie
          data={slices}
          dataKey="value"
          nameKey="label"
          innerRadius="55%"
          outerRadius="85%"
          stroke="var(--surface-1)"
          strokeWidth={2}
        >
          {slices.map((point, index) => (
            <Cell key={point.label} fill={SERIES[index]} />
          ))}
        </Pie>
        <Tooltip formatter={(value) => formatValue(Number(value), block.format)} />
        <Legend formatter={(value) => <span className="legend-label">{value}</span>} />
      </PieChart>
    );
  },
};

export function ChartRenderer({ block }: RendererProps<"chart">) {
  return (
    <section className="card chart" aria-label={block.title}>
      <h3>{block.title}</h3>
      <div className="chart-area">
        <ResponsiveContainer width="100%" height={280}>
          {BODIES[block.chart_type](block)}
        </ResponsiveContainer>
      </div>
      <details className="chart-data">
        <summary>Show data</summary>
        <table>
          <thead>
            <tr>
              <th scope="col">{block.x_label}</th>
              <th scope="col">{block.y_label}</th>
            </tr>
          </thead>
          <tbody>
            {block.points.map((point) => (
              <tr key={point.label}>
                <td>{point.label}</td>
                <td>{formatValue(point.value, block.format)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}
