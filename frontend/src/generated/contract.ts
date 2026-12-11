// This file is generated from the Pydantic models by `python -m app.codegen`.
// Do not edit it by hand: change the models and regenerate.

import { z } from "zod";

export const AskRequestSchema = z.object({
  question: z.string().min(1).max(500),
}).strict();
export type AskRequest = z.infer<typeof AskRequestSchema>;

export const GenerationMetaSchema = z.object({
  provider: z.string(),
  attempts: z.number().int(),
  repaired: z.boolean(),
  fallback: z.boolean(),
}).strict();
export type GenerationMeta = z.infer<typeof GenerationMetaSchema>;

export const ChartPointSchema = z.object({
  label: z.string(),
  value: z.number(),
}).strict();
export type ChartPoint = z.infer<typeof ChartPointSchema>;

export const ChartBlockSchema = z.object({
  type: z.literal("chart"),
  title: z.string(),
  chart_type: z.enum(["bar", "line", "pie"]),
  x_label: z.string(),
  y_label: z.string(),
  format: z.enum(["currency", "number", "percent"]),
  points: z.array(ChartPointSchema),
}).strict();
export type ChartBlock = z.infer<typeof ChartBlockSchema>;

export const SelectOptionSchema = z.object({
  value: z.string(),
  label: z.string(),
}).strict();
export type SelectOption = z.infer<typeof SelectOptionSchema>;

export const FormFieldSchema = z.object({
  name: z.enum(["metric", "group_by", "region", "category", "channel"]),
  label: z.string(),
  options: z.array(SelectOptionSchema).min(1),
  default: z.string(),
}).strict();
export type FormField = z.infer<typeof FormFieldSchema>;

export const FormBlockSchema = z.object({
  type: z.literal("form"),
  title: z.string(),
  description: z.string().nullable(),
  fields: z.array(FormFieldSchema).min(1),
  submit_label: z.string(),
  result_view: z.enum(["chart", "table"]),
}).strict();
export type FormBlock = z.infer<typeof FormBlockSchema>;

export const KpiBlockSchema = z.object({
  type: z.literal("kpi"),
  label: z.string(),
  value: z.number(),
  format: z.enum(["currency", "number", "percent"]),
}).strict();
export type KpiBlock = z.infer<typeof KpiBlockSchema>;

export const TableColumnSchema = z.object({
  key: z.string(),
  label: z.string(),
  format: z.enum(["currency", "number", "percent"]).nullable(),
}).strict();
export type TableColumn = z.infer<typeof TableColumnSchema>;

export const TableBlockSchema = z.object({
  type: z.literal("table"),
  title: z.string(),
  columns: z.array(TableColumnSchema).min(1),
  rows: z.array(z.record(z.string(), z.union([z.string(), z.number()]))),
  filterable: z.boolean(),
}).strict();
export type TableBlock = z.infer<typeof TableBlockSchema>;

export const TextBlockSchema = z.object({
  type: z.literal("text"),
  title: z.string().nullable(),
  content: z.string(),
}).strict();
export type TextBlock = z.infer<typeof TextBlockSchema>;

export const UiSpecSchema = z.object({
  title: z.string(),
  blocks: z.array(z.discriminatedUnion("type", [TextBlockSchema, KpiBlockSchema, ChartBlockSchema, TableBlockSchema, FormBlockSchema])).min(1),
}).strict();
export type UiSpec = z.infer<typeof UiSpecSchema>;

export const AskResponseSchema = z.object({
  spec: UiSpecSchema,
  meta: GenerationMetaSchema,
}).strict();
export type AskResponse = z.infer<typeof AskResponseSchema>;

/** Submission of an interactive form block; keys match ``ExploreField``. */
export const ExploreRequestSchema = z.object({
  metric: z.enum(["revenue", "units", "orders", "average_order_value"]).optional(),
  group_by: z.enum(["month", "region", "category", "product", "channel"]).optional(),
  region: z.string().max(60).optional(),
  category: z.string().max(60).optional(),
  channel: z.string().max(60).optional(),
  view: z.enum(["chart", "table"]).optional(),
}).strict();
export type ExploreRequest = z.infer<typeof ExploreRequestSchema>;

export const SuggestionsSchema = z.object({
  questions: z.array(z.string()),
}).strict();
export type Suggestions = z.infer<typeof SuggestionsSchema>;
