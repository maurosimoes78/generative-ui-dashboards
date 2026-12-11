import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ApiError, type DashboardApi } from "./api/client";
import { App } from "./App";
import { reducer } from "./components/useDashboard";
import { formatCell, formatTick, formatValue } from "./format";
import { createDefaultRegistry } from "./renderers";
import { response } from "./test/fixtures";

function fakeApi(overrides: Partial<DashboardApi> = {}): DashboardApi {
  return {
    ask: vi.fn().mockResolvedValue(response),
    explore: vi.fn().mockResolvedValue(response),
    suggestions: vi.fn().mockResolvedValue(["Top 5 products by revenue"]),
    ...overrides,
  };
}

describe("App", () => {
  it("asks a question and renders the returned dashboard", async () => {
    const api = fakeApi();
    render(<App api={api} registry={createDefaultRegistry()} />);
    await userEvent.type(screen.getByLabelText("Question"), "overview please");
    await userEvent.click(screen.getByRole("button", { name: "Ask" }));
    expect(await screen.findByRole("heading", { name: "Sales overview" })).toBeInTheDocument();
    expect(api.ask).toHaveBeenCalledWith("overview please");
    expect(screen.getByText(/provider: fake/)).toBeInTheDocument();
  });

  it("asks the initial question from a shared link", async () => {
    const api = fakeApi();
    render(<App api={api} registry={createDefaultRegistry()} initialQuestion="top products" />);
    expect(await screen.findByRole("heading", { name: "Sales overview" })).toBeInTheDocument();
    expect(api.ask).toHaveBeenCalledWith("top products");
  });

  it("runs a suggestion on click", async () => {
    const api = fakeApi();
    render(<App api={api} registry={createDefaultRegistry()} />);
    await userEvent.click(await screen.findByRole("button", { name: "Top 5 products by revenue" }));
    expect(api.ask).toHaveBeenCalledWith("Top 5 products by revenue");
  });

  it("sends form submissions to the explore endpoint", async () => {
    const api = fakeApi();
    render(<App api={api} registry={createDefaultRegistry()} />);
    await userEvent.type(screen.getByLabelText("Question"), "explore");
    await userEvent.click(screen.getByRole("button", { name: "Ask" }));
    await userEvent.click(await screen.findByRole("button", { name: "Explore" }));
    expect(api.explore).toHaveBeenCalledWith({ metric: "revenue", region: "all", view: "table" });
  });

  it("shows errors and keeps the previous dashboard", async () => {
    const ask = vi.fn().mockResolvedValueOnce(response).mockRejectedValueOnce(new ApiError("Server down"));
    render(<App api={fakeApi({ ask })} registry={createDefaultRegistry()} />);
    const input = screen.getByLabelText("Question");
    await userEvent.type(input, "one");
    await userEvent.click(screen.getByRole("button", { name: "Ask" }));
    await screen.findByRole("heading", { name: "Sales overview" });
    await userEvent.type(input, " two");
    await userEvent.click(screen.getByRole("button", { name: "Ask" }));
    expect(await screen.findByText("Server down")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Sales overview" })).toBeInTheDocument();
  });
});

describe("dashboard reducer", () => {
  it("remembers the last good response while loading", () => {
    const ready = reducer({ status: "idle" }, { type: "success", response });
    expect(reducer(ready, { type: "start" })).toEqual({ status: "loading", previous: response });
  });
});

describe("formatting", () => {
  it("formats values by their declared format", () => {
    expect(formatValue(1500, "currency")).toBe("$1,500");
    expect(formatValue(0.256, "percent")).toBe("25.6%");
    expect(formatTick(1_250_000, "currency")).toBe("$1.3M");
    expect(formatCell("North", "number")).toBe("North");
    expect(formatCell(undefined, null)).toBe("");
  });
});
