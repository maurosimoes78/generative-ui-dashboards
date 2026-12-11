import type { AskResponse, BlockOf, UiSpec } from "../contract";

export const kpi: BlockOf<"kpi"> = { type: "kpi", label: "Revenue", value: 1234567.8, format: "currency" };

export const chart: BlockOf<"chart"> = {
  type: "chart",
  title: "Revenue by region",
  chart_type: "bar",
  x_label: "Region",
  y_label: "Revenue",
  format: "currency",
  points: [
    { label: "North", value: 300 },
    { label: "South", value: 100 },
  ],
};

export const table: BlockOf<"table"> = {
  type: "table",
  title: "Sales by product",
  columns: [
    { key: "product", label: "Product", format: null },
    { key: "units", label: "Units sold", format: "number" },
  ],
  rows: [
    { product: "Laptop Pro", units: 12 },
    { product: "Wireless Mouse", units: 40 },
    { product: "Tablet 11", units: 7 },
  ],
  filterable: true,
};

export const form: BlockOf<"form"> = {
  type: "form",
  title: "Build your own view",
  description: null,
  fields: [
    {
      name: "metric",
      label: "Metric",
      default: "revenue",
      options: [
        { value: "revenue", label: "Revenue" },
        { value: "units", label: "Units sold" },
      ],
    },
    {
      name: "region",
      label: "Region",
      default: "all",
      options: [
        { value: "all", label: "All" },
        { value: "North", label: "North" },
      ],
    },
  ],
  submit_label: "Explore",
  result_view: "table",
};

export const text: BlockOf<"text"> = { type: "text", title: null, content: "First.\n\nSecond." };

export const spec: UiSpec = { title: "Sales overview", blocks: [kpi, chart, table, form, text] };

export const response: AskResponse = {
  spec,
  meta: { provider: "fake", attempts: 1, repaired: false, fallback: false },
};
