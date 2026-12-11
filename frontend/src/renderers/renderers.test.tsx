import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Dashboard } from "../components/Dashboard";
import { chart, form, kpi, spec, table, text } from "../test/fixtures";
import { foldSlices } from "./ChartRenderer";
import { createDefaultRegistry, type RendererProps } from "./index";
import { filterRows, sortRows } from "./TableRenderer";

const noop = { explore: vi.fn() };

describe("RendererRegistry", () => {
  it("renders every block type of a spec", () => {
    render(<Dashboard spec={spec} registry={createDefaultRegistry()} actions={noop} />);
    expect(screen.getByRole("heading", { name: "Sales overview" })).toBeInTheDocument();
    expect(screen.getByLabelText("Revenue")).toHaveTextContent("$1,234,568");
    expect(screen.getByRole("heading", { name: chart.title })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: table.title })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Explore" })).toBeInTheDocument();
    expect(screen.getByText("Second.")).toBeInTheDocument();
  });

  it("lets a renderer be replaced without touching the dashboard", () => {
    const Custom = ({ block }: RendererProps<"kpi">) => <p>custom {block.label}</p>;
    const registry = createDefaultRegistry().with("kpi", Custom);
    render(<Dashboard spec={{ title: "t", blocks: [kpi] }} registry={registry} actions={noop} />);
    expect(screen.getByText("custom Revenue")).toBeInTheDocument();
  });

  it("isolates a failing renderer", () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const Broken = () => {
      throw new Error("boom");
    };
    const registry = createDefaultRegistry().with("chart", Broken);
    render(<Dashboard spec={{ title: "t", blocks: [chart, text] }} registry={registry} actions={noop} />);
    expect(screen.getByRole("alert")).toHaveTextContent("This chart block could not be displayed.");
    expect(screen.getByText("First.")).toBeInTheDocument();
  });
});

describe("ChartRenderer", () => {
  it("offers the data as a table", () => {
    render(
      <Dashboard spec={{ title: "t", blocks: [chart] }} registry={createDefaultRegistry()} actions={noop} />,
    );
    const rows = screen.getAllByRole("row");
    expect(within(rows[1]!).getByText("North")).toBeInTheDocument();
    expect(within(rows[1]!).getByText("$300")).toBeInTheDocument();
  });

  it("folds pies beyond eight slices into Other", () => {
    const points = Array.from({ length: 10 }, (_, i) => ({ label: `p${i}`, value: 1 }));
    const folded = foldSlices(points);
    expect(folded).toHaveLength(8);
    expect(folded.at(-1)).toEqual({ label: "Other", value: 3 });
    expect(foldSlices(points.slice(0, 3))).toHaveLength(3);
  });
});

describe("TableRenderer", () => {
  it("filters rows as the user types", async () => {
    render(
      <Dashboard spec={{ title: "t", blocks: [table] }} registry={createDefaultRegistry()} actions={noop} />,
    );
    await userEvent.type(screen.getByLabelText(`Filter ${table.title}`), "laptop");
    expect(screen.getAllByRole("row")).toHaveLength(2);
    await userEvent.clear(screen.getByLabelText(`Filter ${table.title}`));
    await userEvent.type(screen.getByLabelText(`Filter ${table.title}`), "zzz");
    expect(screen.getByText(/No rows match/)).toBeInTheDocument();
  });

  it("sorts by a column when its header is clicked", async () => {
    render(
      <Dashboard spec={{ title: "t", blocks: [table] }} registry={createDefaultRegistry()} actions={noop} />,
    );
    await userEvent.click(screen.getByRole("button", { name: "Units sold" }));
    const first = screen.getAllByRole("row")[1]!;
    expect(first).toHaveTextContent("Wireless Mouse");
    await userEvent.click(screen.getByRole("button", { name: "Units sold" }));
    expect(screen.getAllByRole("row")[1]!).toHaveTextContent("Tablet 11");
  });

  it("exposes pure helpers", () => {
    expect(filterRows(table.rows, "  ")).toBe(table.rows);
    expect(sortRows(table.rows, { key: "product", direction: 1 })[0]).toEqual({
      product: "Laptop Pro",
      units: 12,
    });
  });
});

describe("FormRenderer", () => {
  it("submits the chosen values with the result view", async () => {
    const actions = { explore: vi.fn() };
    render(
      <Dashboard
        spec={{ title: "t", blocks: [form] }}
        registry={createDefaultRegistry()}
        actions={actions}
      />,
    );
    await userEvent.selectOptions(screen.getByLabelText("Metric"), "units");
    await userEvent.selectOptions(screen.getByLabelText("Region"), "North");
    await userEvent.click(screen.getByRole("button", { name: "Explore" }));
    expect(actions.explore).toHaveBeenCalledWith({ metric: "units", region: "North", view: "table" });
  });
});
