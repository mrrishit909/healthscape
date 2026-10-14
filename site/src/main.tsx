import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "lenis/dist/lenis.css";
import "./styles/app.css";
import "./styles/scenes.css";
import { ErrorBoundary } from "./app/ErrorBoundary";
import { App } from "./app/App";
import { getProgress, jumpTo, startEngine } from "./scroll/engine";
import { intro } from "./app/intro";
import { getData } from "./app/data";
import { layout } from "./app/geometry";

// Test and evidence hook (hs = Healthscape): the same instant-jump path the nav uses.
Object.assign(window, {
  __hs: {
    jumpTo, getProgress,
    /** freeze the S00 clock at t ms (evidence frames); -1 releases it */
    freeze: (t: number) => { intro.frozen = t; if (t >= 0) intro.playing = true; },
    introStats: () => ({ playing: intro.playing, G0: layout(document.documentElement.clientWidth, innerHeight).G0 }),
    data: () => { const s = getData(); return s.status === "ready" ? { status: "ready", ledger: s.data.ledger, nMeasures: s.data.nMeasures } : { status: s.status }; },
  },
});

startEngine();
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </StrictMode>,
);
