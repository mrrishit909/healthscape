import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { addFrame } from "../motion/loop";
import { getProgress } from "../scroll/engine";
import { useActiveScene } from "../scroll/hooks";
import { draw, type DrawParams } from "../graphics/tissue";
import { cellStyle, type CellStyle, type CellsInput } from "../graphics/cells";
import { VIOLET, rampCss } from "../graphics/palette";
import { drawWard } from "../graphics/ward";
import type { Weighting } from "../model/layout";
import { queue } from "../model/erlang";
import { Tooltip } from "../components/Tooltip";
import { layout as geo, mix, type Geo } from "./geometry";
import { intro, introTime } from "./intro";
import { useData, type Data } from "./data";
import { motionEnabled } from "../state/motion";
import { phaseAt, echoAt, FULL, ECHO_TOTAL } from "./timeline";
import { view, setView, type View } from "./view";
import { lensReady, useLens } from "./lenses";

const clamp = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
const FLAT = rampCss(VIOLET, 2 / 6);

/** Which camera and opacity a scene asks of the Tissue (VISUAL_DESIGN 3.3). */
export function cameraFor(active: string | null, p: number, w: number, h: number, v: Pick<View, "ward">): { g: Geo; alpha: number; ward: Geo | null } {
  const L = geo(w, h);
  switch (active) {
    case null: case "address": return { g: mix(L.G0, L.G1, p / 0.4), alpha: 1, ward: null };
    case "estimates": return { g: L.G1, alpha: 0.2, ward: null };
    case "evidence": return { g: L.G1, alpha: 0.15, ward: null };
    case "slide": return { g: L.G5, alpha: 1, ward: v.ward ? L.G4 : null };
    case "closing": return { g: L.G0, alpha: 1, ward: null };
    case "beds": return { g: L.G2, alpha: 1, ward: v.ward ? L.G4 : null };
    default: return { g: L.G2, alpha: 1, ward: null };
  }
}

/** point in the unit-disc layout -> cell index (ray casting over the cell rings) */
export function pickCell(data: Data, w: Weighting, ux: number, uy: number): number {
  const t = data.layout[w];
  for (let i = 0; i < t.n.length; i++) {
    const s = t.start[i]!, e = t.start[i + 1]!;
    let inside = false;
    for (let a = s, b = e - 1; a < e; b = a++) {
      const xa = t.x[t.ring[a]!]!, ya = t.y[t.ring[a]!]!, xb = t.x[t.ring[b]!]!, yb = t.y[t.ring[b]!]!;
      if (ya > uy !== yb > uy && ux < ((xb - xa) * (uy - ya)) / (yb - ya) + xa) inside = !inside;
    }
    if (inside) return i;
  }
  return -1;
}

export function cellsInput(d: Data): CellsInput {
  const movers = new Set<string>(((d.facts.records.rank_movers_ghlth?.value as { fips?: string[] } | undefined)?.fips) ?? []);
  const deciles = (d.facts.records.beds_per_1000_deciles?.value as number[] | undefined) ?? [0, 0, 1, 1.4, 1.9, 2.4, 3.2, 4.1, 6.1];
  return { n: d.counties.n, beds_total: d.counties.beds_total, beds_per_1000: d.counties.beds_per_1000, beds_status: d.counties.beds_status, fips: d.counties.fips, state: d.counties.state, bedsDeciles: deciles, movers };
}

/** the drawn disc and ward, for the e2e collision walk (read-only) */
export const tissueGeom = { cx: 0, cy: 0, R: 0, alpha: 1, ward: null as null | { cx: number; cy: number; R: number } };

let wardPattern: CanvasPattern | null = null;
function wardHatch(ctx: CanvasRenderingContext2D) {
  if (wardPattern) return wardPattern;
  const c = document.createElement("canvas"); c.width = c.height = 8;
  const g = c.getContext("2d")!; g.strokeStyle = "rgba(105,13,226,0.9)"; g.lineWidth = 1.5;
  g.beginPath(); g.moveTo(0, 8); g.lineTo(8, 0); g.stroke();
  wardPattern = ctx.createPattern(c, "repeat")!;
  return wardPattern;
}
export function wardNumbers(w: NonNullable<View["ward"]>) {
  const lam = (w.occupancy * w.c * w.surge) / w.los;
  const q = queue({ c: w.c, lambda_per_day: lam, los_days: w.los });
  const lit = Math.round((w.surge <= 1 ? w.occupancy * w.surge : w.occupancy) * w.c);
  const added = w.surge > 1 ? Math.min(w.c - lit, Math.round((w.surge - 1) * w.occupancy * w.c)) : 0;
  const lq = q.lq ?? Infinity;
  return { q, lit, added, queueCells: Number.isFinite(lq) ? Math.min(20, Math.round(lq)) : 20, queueMore: Number.isFinite(lq) ? Math.max(0, Math.round(lq) - 20) : 0 };
}

export function TissueLayer() {
  const ref = useRef<HTMLCanvasElement>(null);
  const ds = useData();
  const active = useActiveScene();
  const v = useSyncExternalStore(view.subscribe, view.get, view.get);
  const [tip, setTip] = useState<{ x: number; y: number; text: string } | null>(null);
  const data = ds.status === "ready" ? ds.data : null;
  const eA = useLens(data ? v.measure : null);
  const eB = useLens(data && v.dim.kind === "agree" ? v.dim.b : null);
  const pairA = lensReady(eA), pairB = lensReady(eB);
  const input = useMemo(() => (data ? cellsInput(data) : null), [data]);
  const style: CellStyle | null = useMemo(
    () => (data && input && (v.surface === "beds" || pairA) ? cellStyle(v, pairA, pairB, input) : null),
    [data, input, v.surface, v.type, v.values, v.dim, v.measure, pairA, pairB], // eslint-disable-line react-hooks/exhaustive-deps
  );
  const activeRef = useRef(active); const viewRef = useRef(v);
  useEffect(() => { activeRef.current = active; }, [active]);
  useEffect(() => { viewRef.current = v; }, [v]);
  const dirty = useRef(0);
  useEffect(() => { dirty.current++; }, [style, v.weight, v.alpha, v.ward, v.echoStart, active]);
  const cam = useRef<{ cx: number; cy: number; R: number; alpha: number } | null>(null);
  const morph = useRef(0);
  const lit = useRef<Float32Array | null>(null);
  const hit = useRef({ cx: 0, cy: 0, R: 1, w: "PEOPLE" as Weighting });
  const dataRef = useRef<Data | null>(null);
  const styleRef = useRef<CellStyle | null>(null);
  useEffect(() => { dataRef.current = data; styleRef.current = style; dirty.current++; }, [data, style]);

  useEffect(() => {
    const cv = ref.current!;
    const ctx = cv.getContext("2d")!;
    let W = 0, H = 0, dpr = 1, sig = "", last = 0;
    const size = () => {
      W = document.documentElement.clientWidth; H = innerHeight;
      dpr = Math.min(W < 768 ? 1.5 : 2, devicePixelRatio || 1);
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      cv.style.width = `${W}px`; cv.style.height = `${H}px`;
      sig = ""; cam.current = null;
    };
    size();
    addEventListener("resize", size);
    const off = addFrame((now) => {
      const dt = last ? Math.min(100, now - last) : 16; last = now;
      const vv = viewRef.current, a = activeRef.current;
      const motion = motionEnabled();
      const playing = intro.playing && motion;
      const t = playing ? introTime(now) : 99999;
      const p = getProgress("address");
      const target = cameraFor(a, p, W, H, vv);
      const c = cam.current;
      const tau = playing || a === "address" ? 60 : 160;
      const k = motion && c ? 1 - Math.exp(-dt / tau) : 1;
      const next = c
        ? { cx: c.cx + (target.g.c[0] - c.cx) * k, cy: c.cy + (target.g.c[1] - c.cy) * k, R: Math.exp(Math.log(c.R) + (Math.log(target.g.R) - Math.log(c.R)) * k), alpha: c.alpha + (target.alpha * vv.alpha - c.alpha) * k }
        : { cx: target.g.c[0], cy: target.g.c[1], R: target.g.R, alpha: target.alpha * vv.alpha };
      cam.current = next;
      // weight morph: a cross-fade of the two exact tessellations (county cells do not share vertices), 1.2 s
      const wt = vv.weight === "PLACES" ? 1 : 0;
      const mk = motion ? dt / 1200 : 1;
      morph.current = morph.current < wt ? Math.min(wt, morph.current + mk) : Math.max(wt, morph.current - mk);
      let echo = vv.echoStart > 0 ? now - vv.echoStart : -1;
      if (echo > ECHO_TOTAL) { echo = -1; setView({ echoStart: 0 }); }
      const settled = Math.abs(next.cx - target.g.c[0]) + Math.abs(next.cy - target.g.c[1]) + Math.abs(next.R - target.g.R) + Math.abs(next.alpha - target.alpha * vv.alpha) < 0.4;
      const animating = playing || echo >= 0 || !settled || morph.current !== wt;
      const key = `${dirty.current}|${animating ? Math.round(now / 16) : 0}|${W}x${H}`;
      if (key === sig && !animating) return;
      sig = key;
      hit.current = { cx: next.cx, cy: next.cy, R: next.R, w: wt >= 0.5 ? "PLACES" : "PEOPLE" };
      Object.assign(tissueGeom, { cx: next.cx, cy: next.cy, R: next.R, alpha: next.alpha, ward: vv.ward && target.ward ? { cx: target.ward.c[0], cy: target.ward.c[1], R: target.ward.R } : null });
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const flatAlpha = playing ? clamp((t - 300) / 200) : 1;
      const d = dataRef.current, st = styleRef.current;
      if (!d || !st) {
        ctx.clearRect(0, 0, W, H);
        ctx.fillStyle = "rgba(255,255,255,0.08)";
        ctx.beginPath(); ctx.arc(next.cx, next.cy, next.R, 0, Math.PI * 2); ctx.fill();
        if (playing && flatAlpha > 0) { ctx.globalAlpha = flatAlpha * next.alpha; ctx.fillStyle = FLAT; ctx.beginPath(); ctx.arc(next.cx, next.cy, next.R, 0, Math.PI * 2); ctx.fill(); ctx.globalAlpha = 1; }
        return;
      }
      const n = d.lens.n;
      let phase = FULL, fuse = 0;
      if (playing) phase = phaseAt(t);
      else if (echo >= 0) { const e = echoAt(echo); phase = e.phase; fuse = e.fuse; }
      const useLit = playing || echo >= 0;
      const relit = phase.colored;
      const status = st.status;
      const bloom = a === null || a === "address" || a === "closing";
      const base: Omit<DrawParams, "w" | "alpha" | "clear"> = {
        cx: next.cx, cy: next.cy, R: next.R, dpr,
        seamRegion: phase.seamRegion, seamState: phase.seamState, seamCounty: phase.seamCounty,
        color: relit ? st.colors : null, flat: FLAT, lit: null, status, wide: st.wide, hatch: phase.hatch, bloom,
      };
      const draws: { w: Weighting; alpha: number }[] = morph.current <= 0 ? [{ w: "PEOPLE", alpha: 1 }] : morph.current >= 1 ? [{ w: "PLACES", alpha: 1 }] : [{ w: "PEOPLE", alpha: 1 }, { w: "PLACES", alpha: morph.current }];
      draws.forEach((dw, i) => {
        let litArr: Float32Array | null = null;
        if (useLit) {
          if (!lit.current || lit.current.length !== n) lit.current = new Float32Array(n);
          const cx = d.prep.cx[dw.w];
          for (let j = 0; j < n; j++) lit.current[j] = phase.relight((cx[j]! + 1) / 2);
          litArr = lit.current;
        }
        draw(ctx, d.prep, { ...base, w: dw.w, lit: litArr, alpha: next.alpha * dw.alpha * (playing ? flatAlpha : 1) * (fuse > 0 ? 1 : 1), clear: i === 0, bloom: bloom && i === 0 }, W, H);
      });
      const wd = vv.ward;
      if (wd && target.ward) {
        const w = wardNumbers(wd);
        const wg = target.ward;
        drawWard(ctx, { cx: wg.c[0], cy: wg.c[1], R: wg.R, c: wd.c, lit: w.lit, added: w.added, queue: w.queueCells, queueMore: w.queueMore, alpha: 1 }, wardHatch(ctx));
      }
    }, 30);
    const onMove = (e: PointerEvent) => {
      const d = dataRef.current;
      if (!d || viewRef.current.ward || activeRef.current === "estimates" || activeRef.current === "evidence") { setTip(null); return; }
      const h = hit.current;
      const ux = (e.clientX - h.cx) / h.R, uy = -(e.clientY - h.cy) / h.R;
      if (ux * ux + uy * uy > 1) { setTip(null); return; }
      const i = pickCell(d, h.w, ux, uy);
      if (i < 0) { setTip(null); return; }
      const s = styleRef.current?.status[i] ?? 0;
      const lensP = lensReady(peek(viewRef.current.measure));
      const L = lensP ? lensP[viewRef.current.type] : null;
      const surface = viewRef.current.surface;
      let val: string;
      if (surface === "beds") val = d.counties.beds_status[i] === 1 ? "BEDS NOT ASSIGNABLE TO A COUNTY" : d.counties.beds_total[i] === 0 ? "NO ACTIVE HOSPITAL IN THIS COUNTY" : `${d.counties.beds_per_1000[i]!.toFixed(1)} BEDS PER 1,000 ADULTS`;
      else if (s === 0 && L) val = `${(L.value[i]! / 10).toFixed(1)}%`;
      else val = s === 1 ? "NOT IN THIS RELEASE" : s === 2 ? "SUPPRESSED (UNDER 50 PEOPLE)" : "NO VALUE";
      setTip({ x: e.clientX, y: e.clientY, text: `${d.counties.name[i]!.toUpperCase()}, ${d.counties.state[i]} · ${val}` });
    };
    const onClick = (e: MouseEvent) => {
      const d = dataRef.current;
      if (!d || viewRef.current.ward) return;
      const el = e.target as HTMLElement | null;
      if (el?.closest("button, a, input, select, label, [role=slider], [role=tab], .inspector, .sheet, .nav-bar, .menu-pill, .menu-panel, .story-card, .slide-rail")) return;
      const a = activeRef.current;
      if (!["people", "places", "small", "together", "beds", "slide", "address"].includes(a ?? "address")) return;
      const h = hit.current;
      const ux = (e.clientX - h.cx) / h.R, uy = -(e.clientY - h.cy) / h.R;
      if (ux * ux + uy * uy > 1) return;
      const i = pickCell(d, h.w, ux, uy);
      if (i >= 0) setView({ selected: i });
    };
    let lastMove = 0;
    const throttled = (e: PointerEvent) => { const n = performance.now(); if (n - lastMove > 80) { lastMove = n; onMove(e); } };
    addEventListener("pointermove", throttled);
    addEventListener("click", onClick);
    return () => { off(); removeEventListener("resize", size); removeEventListener("pointermove", throttled); removeEventListener("click", onClick); };
  }, []);

  return (
    <>
      <canvas ref={ref} className="tissue-layer" aria-hidden="true" />
      <Tooltip x={tip?.x ?? 0} y={tip?.y ?? 0} visible={!!tip} id="tissue-tip">{tip?.text}</Tooltip>
    </>
  );
}
import { peekLens as peek } from "./lenses";
