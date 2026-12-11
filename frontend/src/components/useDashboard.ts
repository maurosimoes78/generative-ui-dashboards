import { useCallback, useReducer, useRef } from "react";
import type { DashboardApi } from "../api/client";
import type { AskResponse, ExploreRequest } from "../contract";

export type DashboardState =
  | { status: "idle" }
  | { status: "loading"; previous: AskResponse | null }
  | { status: "ready"; response: AskResponse }
  | { status: "error"; message: string; previous: AskResponse | null };

type Action =
  { type: "start" } | { type: "success"; response: AskResponse } | { type: "failure"; message: string };

function lastResponse(state: DashboardState): AskResponse | null {
  if (state.status === "ready") return state.response;
  if (state.status === "idle") return null;
  return state.previous;
}

export function reducer(state: DashboardState, action: Action): DashboardState {
  switch (action.type) {
    case "start":
      return { status: "loading", previous: lastResponse(state) };
    case "success":
      return { status: "ready", response: action.response };
    case "failure":
      return { status: "error", message: action.message, previous: lastResponse(state) };
  }
}

/** Drives one dashboard; a newer request always wins over a slower older one. */
export function useDashboard(api: DashboardApi) {
  const [state, dispatch] = useReducer(reducer, { status: "idle" });
  const latest = useRef(0);

  const run = useCallback(async (request: () => Promise<AskResponse>) => {
    const id = ++latest.current;
    dispatch({ type: "start" });
    try {
      const response = await request();
      if (id === latest.current) dispatch({ type: "success", response });
    } catch (error) {
      if (id === latest.current) {
        dispatch({ type: "failure", message: error instanceof Error ? error.message : String(error) });
      }
    }
  }, []);

  const ask = useCallback((question: string) => run(() => api.ask(question)), [api, run]);
  const explore = useCallback((request: ExploreRequest) => run(() => api.explore(request)), [api, run]);

  return { state, ask, explore, current: lastResponse(state) };
}
