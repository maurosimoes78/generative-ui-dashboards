import type { RendererProps } from "./registry";

/** Plain text only: model output is never injected as HTML. */
export function TextRenderer({ block }: RendererProps<"text">) {
  const paragraphs = block.content.split(/\n{2,}/).filter((p) => p.trim() !== "");
  return (
    <section className="card text-block">
      {block.title && <h3>{block.title}</h3>}
      {paragraphs.map((paragraph, index) => (
        <p key={index}>{paragraph}</p>
      ))}
    </section>
  );
}
