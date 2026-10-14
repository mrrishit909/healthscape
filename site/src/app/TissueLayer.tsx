import { useEffect, useMemo, useRef, useState } from "react";
import { addFrame } from "../motion/loop";
import { getProgress } from "../scroll/engine";
import { useActiveScene } from "../scroll/hooks";
import { draw, cellColors, type DrawParams } from "../graphics/tissue";
import { VIOLET, rampCss } from "../graphics/palette";
import { decilePos } from "../model/lens";
import type { Weighting } from "../model/layout";
import { Tooltip } from "../components/Tooltip";
import { layout as geo, mix, type Geo } from "./geometry";
import { intro, introTime } from "./intro";
import { useData, type Data } from "./data";
import { motionEnabled } from "../state/motion";

const clamp = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
const FLAT = rampCss(VIOLET, 2 / 6);

/** Which camera and opacity a scene asks of the Tissue (VISUAL_DESIGN 3.3). */
export function cameraFor(active: string | null, p: number, w: number, h: number): { g: Geo; alpha: number } {
  const L = geo(w, h);
  if (active === null || active === "address") return { g: mix(L.G0, L.G1, p / 0.4), alpha: 1 };
  if (active === "estimates") return { g: L.G1, alpha: 0.2 };
  if (active === "closing") return { g: L.G0, alpha: 1 };
  return { g: L.G2, alpha: 1 };
}

/** point in the unit-disc layout -> cell index (ray casting over the cell rings) */
function pick(data: Data, w: Weighting, ux: number, uy: number): number {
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

export function TissueLayer() {
  const ref = useRef<HTMLCanvasElement>(null);
  const ds = useData();
  const active = useActiveScene();
  const activeRef = useRef(active);
  const [tip, setTip] = useState<{ x: number; y: number; text: string } | null>(null);
  const data = ds.status === "ready" ? ds.data : null;
  const colors = useMemo(() => {
    if (!data) return null;
    const k = data.lensFile.crude, knots = [k.min!, ...k.deciles, k.max!];
    const pos = new Float32Array(data.lens.n);
    for (let i = 0; i < pos.length; i++) pos[i] = data.lens.status[i] === 0 ? decilePos(data.lens.value[i]! / 10, knots) : 0;
    return cellColors(pos, data.lens.status);
  }, [data]);
  const lit = useRef<Float32Array | null>(null);
  const view = useRef({ cx: 0, cy: 0, R: 1, w: "PEOPLE" as Weighting });
  useEffect(() => { activeRef.current = active; }, [active]);

  useEffect(() => {
    const cv = ref.current!;
    const ctx = cv.getContext("2d")!;
    let W = 0, H = 0, dpr = 1, sig = "";
    const size = () => {
      W = document.documentElement.clientWidth; H = innerHeight;
      dpr = Math.min(W < 768 ? 1.5 : 2, devicePixelRatio || 1);
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      cv.style.width = `${W}px`; cv.style.height = `${H}px`;
      sig = "";
    };
    size();
    addEventListener("resize", size);
    const off = addFrame((now) => {
      const playing = intro.playing && motionEnabled();
      const t = playing ? introTime(now) : 99999;
      const a = activeRef.current;
      const p = getProgress("address");
      const { g, alpha } = cameraFor(a, p, W, H);
      const key = `${data ? 1 : 0}|${playing ? Math.round(t / 16) : "x"}|${g.c[0].toFixed(1)}|${g.c[1].toFixed(1)}|${g.R.toFixed(1)}|${alpha}|${W}x${H}`;
      if (key === sig) return;
      sig = key;
      view.current = { cx: g.c[0], cy: g.c[1], R: g.R, w: "PEOPLE" };
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const flatAlpha = playing ? clamp((t - 300) / 200) : 1;
      if (!data || !colors) {
        // initial / loading: the silhouette at 8% white, then the undivided disc (no light is drawn without data)
        ctx.clearRect(0, 0, W, H);
        ctx.globalAlpha = 1;
        ctx.fillStyle = "rgba(255,255,255,0.08)";
        ctx.beginPath(); ctx.arc(g.c[0], g.c[1], g.R, 0, Math.PI * 2); ctx.fill();
        if (playing && flatAlpha > 0) { ctx.globalAlpha = flatAlpha * alpha; ctx.fillStyle = FLAT; ctx.beginPath(); ctx.arc(g.c[0], g.c[1], g.R, 0, Math.PI * 2); ctx.fill(); ctx.globalAlpha = 1; }
        return;
      }
      const n = data.lens.n;
      let seamRegion = 1, seamState = 1, seamCounty = 1, hatch = 1, litArr: Float32Array | null = null;
      if (playing) {
        seamRegion = clamp((t - 700) / 700); seamState = clamp((t - 1300) / 700); seamCounty = clamp((t - 1900) / 600);
        hatch = clamp((t - 3400) / 500);
        if (!lit.current || lit.current.length !== n) lit.current = new Float32Array(n);
        const cx = data.prep.cx.PEOPLE;
        for (let i = 0; i < n; i++) lit.current[i] = clamp((t - 2300 - ((cx[i]! + 1) / 2) * 900) / 350);
        litArr = lit.current;
      }
      const params: DrawParams = {
        w: "PEOPLE", cx: g.c[0], cy: g.c[1], R: g.R, dpr, seamRegion, seamState, seamCounty,
        color: playing && t < 2300 ? null : colors, flat: FLAT, lit: litArr, status: data.lens.status, wide: data.lens.wide,
        hatch, alpha: alpha * (playing ? flatAlpha : 1), bloom: a === null || a === "address" || a === "closing",
      };
      draw(ctx, data.prep, params, W, H);
    }, 30);
    const onMove = (e: PointerEvent) => {
      if (!data) return;
      const v = view.current;
      const ux = (e.clientX - v.cx) / v.R, uy = -(e.clientY - v.cy) / v.R;
      if (ux * ux + uy * uy > 1 || activeRef.current === "estimates") { setTip(null); return; }
      const i = pick(data, v.w, ux, uy);
      if (i < 0) { setTip(null); return; }
      const s = data.lens.status[i]!;
      const val = s === 0 ? `${(data.lens.value[i]! / 10).toFixed(1)}% · ${data.measure.short_label.toUpperCase()}` : s === 1 ? "NOT IN THIS RELEASE" : "SUPPRESSED (UNDER 50 PEOPLE)";
      setTip({ x: e.clientX, y: e.clientY, text: `${data.counties.name[i]!.toUpperCase()}, ${data.counties.state[i]} · ${val}` });
    };
    let last = 0;
    const throttled = (e: PointerEvent) => { const n = performance.now(); if (n - last > 80) { last = n; onMove(e); } };
    addEventListener("pointermove", throttled);
    return () => { off(); removeEventListener("resize", size); removeEventListener("pointermove", throttled); };
  }, [data, colors]);

  return (
    <>
      <canvas ref={ref} className="tissue-layer" aria-hidden="true" />
      <Tooltip x={tip?.x ?? 0} y={tip?.y ?? 0} visible={!!tip} id="tissue-tip">{tip?.text}</Tooltip>
    </>
  );
}
