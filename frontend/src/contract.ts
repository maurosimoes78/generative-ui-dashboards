// Convenience aliases over the generated contract. The generated module stays the
// single source of truth; this file only names a few derived types.
export * from "./generated/contract";

import type { UiSpec } from "./generated/contract";

export type UiBlock = UiSpec["blocks"][number];
export type BlockType = UiBlock["type"];
export type BlockOf<T extends BlockType> = Extract<UiBlock, { type: T }>;
