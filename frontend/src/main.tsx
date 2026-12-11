import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { HttpDashboardApi } from "./api/client";
import { App } from "./App";
import { createDefaultRegistry } from "./renderers";
import "./styles.css";

// Composition root of the web app: concrete adapters are chosen only here.
const api = new HttpDashboardApi();
const registry = createDefaultRegistry();
const initialQuestion = new URLSearchParams(window.location.search).get("q") ?? "";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App api={api} registry={registry} initialQuestion={initialQuestion} />
  </StrictMode>,
);
