import type { KpiBlock } from "./contract";

export type ValueFormat = KpiBlock["format"];

const formatters: Record<ValueFormat, Intl.NumberFormat> = {
  currency: new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }),
  number: new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 }),
  percent: new Intl.NumberFormat("en-US", { style: "percent", maximumFractionDigits: 1 }),
};

const compact = new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 });

export function formatValue(value: number, format: ValueFormat): string {
  return formatters[format].format(value);
}

/** Short form for axis ticks: "$1.2M", "3.4K". */
export function formatTick(value: number, format: ValueFormat): string {
  if (format === "percent") return formatters.percent.format(value);
  const short = compact.format(value);
  return format === "currency" ? `$${short}` : short;
}

export function formatCell(value: string | number | undefined, format: ValueFormat | null): string {
  if (value === undefined) return "";
  if (typeof value === "string" || format === null) return String(value);
  return formatValue(value, format);
}
