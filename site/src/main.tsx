import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "lenis/dist/lenis.css";
import "./styles/app.css";
import "./styles/scenes.css";
import { ErrorBoundary } from "./app/ErrorBoundary";
import { App } from "./app/App";
import { getActive, getProgress, jumpTo, startEngine } from "./scroll/engine";
import { intro } from "./app/intro";
import { getData } from "./app/data";
import { layout } from "./app/geometry";
import { view, setView } from "./app/view";
import { tissueGeom } from "./app/TissueLayer";
import { wardNumbers } from "./app/TissueLayer";

// Test and evidence hook (hs = Healthscape): the same instant-jump path the nav uses.
Object.assign(window, {
  __hs: {
    jumpTo, getProgress,
    /** freeze the S00 clock at t ms (evidence frames); -1 releases it */
    freeze: (t: number) => { intro.frozen = t; if (t >= 0) intro.playing = true; },
    introStats: () => ({ playing: intro.playing, G0: layout(document.documentElement.clientWidth, innerHeight).G0 }),
    debug: () => ({ frames: 2, scene: getActive() }),
    view: () => ({ ...view.get() }),
    set: (p: Parameters<typeof setView>[0]) => setView(p),
    marks: () => [] as { name: string; x: number; y: number; w: number; h: number }[],
    discs: () => (tissueGeom.alpha >= 0.3 ? [{ cx: tissueGeom.cx, cy: tissueGeom.cy, R: tissueGeom.R }] : []),
    ward: (w: Parameters<typeof wardNumbers>[0]) => { const r = wardNumbers(w); return { ...r.q, lit: r.lit, added: r.added, queueCells: r.queueCells }; },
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
