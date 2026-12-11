import { describe, expect, it, vi } from "vitest";
import { response } from "../test/fixtures";
import { ApiError, HttpDashboardApi } from "./client";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

describe("HttpDashboardApi", () => {
  it("posts the question and returns the validated response", async () => {
    const fetchFn = vi.fn().mockResolvedValue(jsonResponse(response));
    const api = new HttpDashboardApi("http://api", fetchFn);

    await expect(api.ask("hello")).resolves.toEqual(response);
    const [url, init] = fetchFn.mock.calls[0]!;
    expect(url).toBe("http://api/api/ask");
    expect(JSON.parse(init.body)).toEqual({ question: "hello" });
  });

  it("rejects a response that breaks the contract", async () => {
    const broken = { ...response, spec: { title: "x", blocks: [{ type: "video" }] } };
    const api = new HttpDashboardApi("", vi.fn().mockResolvedValue(jsonResponse(broken)));
    await expect(api.ask("hello")).rejects.toThrow(/Unexpected response shape at "spec.blocks.0/);
  });

  it("validates requests before sending them", async () => {
    const fetchFn = vi.fn();
    const api = new HttpDashboardApi("", fetchFn);
    await expect(api.ask("")).rejects.toThrow(/Invalid request at "question"/);
    await expect(api.explore({ metric: "profit" } as never)).rejects.toThrow(/Invalid request at "metric"/);
    expect(fetchFn).not.toHaveBeenCalled();
  });

  it("surfaces the server detail message on HTTP errors", async () => {
    const api = new HttpDashboardApi(
      "",
      vi.fn().mockResolvedValue(jsonResponse({ detail: "Unknown region" }, 422)),
    );
    const error = await api.explore({ region: "Atlantis" }).catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ message: "Unknown region", status: 422 });
  });

  it("reports network failures", async () => {
    const api = new HttpDashboardApi("", vi.fn().mockRejectedValue(new TypeError("offline")));
    await expect(api.suggestions()).rejects.toThrow("The server is unreachable.");
  });

  it("unwraps suggestions", async () => {
    const api = new HttpDashboardApi("", vi.fn().mockResolvedValue(jsonResponse({ questions: ["a", "b"] })));
    await expect(api.suggestions()).resolves.toEqual(["a", "b"]);
  });
});
