import type { ZodType } from "zod";
import {
  AskRequestSchema,
  AskResponseSchema,
  ExploreRequestSchema,
  SuggestionsSchema,
  type AskResponse,
  type ExploreRequest,
} from "../contract";

/** Port used by the UI; the HTTP adapter below is one implementation. */
export interface DashboardApi {
  ask(question: string): Promise<AskResponse>;
  explore(request: ExploreRequest): Promise<AskResponse>;
  suggestions(): Promise<string[]>;
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status?: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type Fetch = typeof fetch;

/**
 * Adapter over the HTTP API. Every request and response is validated against the
 * generated Zod schemas, so a contract mismatch surfaces as a clear error instead
 * of a broken render.
 */
export class HttpDashboardApi implements DashboardApi {
  constructor(
    private readonly baseUrl = "",
    private readonly fetchFn: Fetch = (...args) => fetch(...args),
  ) {}

  async ask(question: string): Promise<AskResponse> {
    const body = validate(AskRequestSchema, { question }, "Invalid request");
    return this.post("/api/ask", body, AskResponseSchema);
  }

  async explore(request: ExploreRequest): Promise<AskResponse> {
    const body = validate(ExploreRequestSchema, request, "Invalid request");
    return this.post("/api/explore", body, AskResponseSchema);
  }

  async suggestions(): Promise<string[]> {
    const body = await this.request("/api/suggestions", { method: "GET" }, SuggestionsSchema);
    return body.questions;
  }

  private post<T>(path: string, body: unknown, schema: ZodType<T>): Promise<T> {
    return this.request(
      path,
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) },
      schema,
    );
  }

  private async request<T>(path: string, init: RequestInit, schema: ZodType<T>): Promise<T> {
    let response: Response;
    try {
      response = await this.fetchFn(`${this.baseUrl}${path}`, init);
    } catch {
      throw new ApiError("The server is unreachable.");
    }
    if (!response.ok) {
      throw new ApiError(await errorMessage(response), response.status);
    }
    return validate(schema, await response.json(), "Unexpected response shape");
  }
}

/** Parses with a generated schema and turns the first issue into a readable ApiError. */
function validate<T>(schema: ZodType<T>, value: unknown, context: string): T {
  const parsed = schema.safeParse(value);
  if (parsed.success) return parsed.data;
  const issue = parsed.error.issues[0];
  throw new ApiError(`${context} at "${issue?.path.join(".")}": ${issue?.message}`);
}

async function errorMessage(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json();
    if (body && typeof body === "object" && "detail" in body && typeof body.detail === "string") {
      return body.detail;
    }
  } catch {
    // Fall through to the generic message.
  }
  return `Request failed with HTTP ${response.status}.`;
}
