import type { ComponentType, ReactNode } from "react";
import type { BlockOf, BlockType, ExploreRequest, UiBlock } from "../contract";

/** Callbacks a renderer may use to drive the dashboard (e.g. form submission). */
export interface DashboardActions {
  explore(request: ExploreRequest): void;
}

export interface RendererProps<T extends BlockType> {
  block: BlockOf<T>;
  actions: DashboardActions;
}

export type Renderer<T extends BlockType> = ComponentType<RendererProps<T>>;

/** One renderer per block type; the mapped type makes a missing entry a compile error. */
export type RendererCatalog = { [T in BlockType]: Renderer<T> };

/**
 * Registry + Factory: resolves the React component for a block by its
 * discriminator. New block types are supported by registering a renderer, with
 * no change to the dashboard that uses the registry (Open/Closed).
 */
export class RendererRegistry {
  private readonly catalog: RendererCatalog;

  constructor(catalog: RendererCatalog) {
    this.catalog = { ...catalog };
  }

  with<T extends BlockType>(type: T, renderer: Renderer<T>): RendererRegistry {
    return new RendererRegistry({ ...this.catalog, [type]: renderer });
  }

  resolve<T extends BlockType>(type: T): Renderer<T> {
    return this.catalog[type];
  }

  render(block: UiBlock, actions: DashboardActions): ReactNode {
    // TypeScript cannot correlate `block.type` with `block` across a union, so the
    // pairing guaranteed by RendererCatalog is restated here with one cast.
    const Component = this.resolve(block.type) as ComponentType<{
      block: UiBlock;
      actions: DashboardActions;
    }>;
    return <Component block={block} actions={actions} />;
  }
}
