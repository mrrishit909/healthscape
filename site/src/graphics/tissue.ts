/** The Tissue: 3,144 county cells as one lit disc (VISUAL_DESIGN "The Tissue: encoding"). Canvas2D; redrawn on change, never per idle frame. */
import type { Layout, Weighting } from "../model/layout";
import { VIOLET, rampCss, type Ramp } from "./palette";

export interface TissuePrep {
  layout: Layout;
  /** cell centroids per weighting, unit disc */ cx: Record<Weighting, Float32Array>; cy: Record<Weighting, Float32Array>;
  /** region border segments x1,y1,x2,y2 per weighting */ regionEdges: Record<Weighting, Float32Array>;
}

export function prepare(layout: Layout): TissuePrep {
  const cx = {} as TissuePrep["cx"], cy = {} as TissuePrep["cy"], regionEdges = {} as TissuePrep["regionEdges"];
  const q = layout.meta.coordinate_scale;
  for (const w of ["PEOPLE", "PLACES"] as const) {
    const t = layout[w], n = t.n.length;
    const x = new Float32Array(n), y = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      let sx = 0, sy = 0;
      const s = t.start[i]!, e = t.start[i + 1]!;
      for (let k = s; k < e; k++) { sx += t.x[t.ring[k]!]!; sy += t.y[t.ring[k]!]!; }
      x[i] = sx / (e - s); y[i] = sy / (e - s);
    }
    cx[w] = x; cy[w] = y;
    // region borders: ring edges shared by two states of different Census region
    const sxs = layout.stateX[w], sys = layout.stateY[w];
    const seen = new Map<string, number>();
    const out: number[] = [];
    for (let s = 0; s < 51; s++) {
      const a = layout.stateStart[s]!, b = layout.stateStart[s + 1]!;
      for (let k = a; k < b; k++) {
        const p = layout.stateRing[k]!, r = layout.stateRing[k + 1 < b ? k + 1 : a]!;
        const key = [Math.round(sxs[p]! * q), Math.round(sys[p]! * q), Math.round(sxs[r]! * q), Math.round(sys[r]! * q)];
        const kk = key[0]! < key[2]! || (key[0] === key[2] && key[1]! < key[3]!) ? key.join(",") : [key[2], key[3], key[0], key[1]].join(",");
        const prev = seen.get(kk);
        if (prev === undefined) seen.set(kk, s);
        else if (layout.meta.states[prev]!.region !== layout.meta.states[s]!.region) out.push(sxs[p]!, sys[p]!, sxs[r]!, sys[r]!);
      }
    }
    regionEdges[w] = Float32Array.from(out);
  }
  return { layout, cx, cy, regionEdges };
}

export interface DrawParams {
  w: Weighting; cx: number; cy: number; R: number; dpr: number;
  /** 0..1 each */ seamRegion: number; seamState: number; seamCounty: number;
  /** per cell: colour css, or null = flat `flat` */ color: (string | null)[] | null; flat: string;
  /** per cell 0..1 light-on progress (relight), null = all on */ lit: Float32Array | null;
  status: Uint8Array | null; wide: Uint8Array | null; hatch: number;
  alpha: number; bloom: boolean; clear?: boolean;
}

const patterns = new Map<string, CanvasPattern>();
function pattern(ctx: CanvasRenderingContext2D, kind: "sparse" | "cross" | "wide", dpr: number): CanvasPattern {
  const key = `${kind}${dpr}`;
  let p = patterns.get(key);
  if (p) return p;
  const pitch = kind === "sparse" ? 7 : kind === "cross" ? 6 : 4;
  const c = document.createElement("canvas");
  c.width = c.height = Math.round(pitch * dpr);
  const g = c.getContext("2d")!;
  g.scale(dpr, dpr);
  g.lineWidth = kind === "wide" ? 1.4 : 1.1;
  const draw = (flip: boolean, col: string) => {
    g.strokeStyle = col; g.beginPath();
    for (const o of [-pitch, 0, pitch]) { g.moveTo(flip ? pitch + o : o, 0); g.lineTo(flip ? o : pitch + o, pitch); }
    g.stroke();
  };
  if (kind === "sparse") draw(false, "rgba(255,255,255,0.22)");
  else if (kind === "cross") { draw(false, "rgba(255,255,255,0.45)"); draw(true, "rgba(255,255,255,0.45)"); }
  else draw(true, "rgba(0,0,0,0.65)");
  p = ctx.createPattern(c, "repeat")!;
  patterns.set(key, p);
  return p;
}

export function draw(ctx: CanvasRenderingContext2D, prep: TissuePrep, p: DrawParams, width: number, height: number) {
  const t = prep.layout[p.w];
  const { cx, cy, R } = p;
  ctx.setTransform(p.dpr, 0, 0, p.dpr, 0, 0);
  if (p.clear !== false) ctx.clearRect(0, 0, width, height);
  ctx.globalAlpha = p.alpha;
  const X = (i: number) => cx + t.x[i]! * R, Y = (i: number) => cy - t.y[i]! * R;
  if (p.bloom) {
    // rim bloom: the disc blurred under itself (S00 and S08 only)
    ctx.save();
    ctx.filter = `blur(${Math.round(24)}px)`;
    ctx.globalAlpha = 0.22 * p.alpha;
    ctx.fillStyle = p.flat; ctx.beginPath(); ctx.arc(cx, cy, R * 0.97, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
    ctx.globalAlpha = p.alpha;
  }
  const n = t.n.length;
  const flat = p.flat;
  for (let i = 0; i < n; i++) {
    const s = t.start[i]!, e = t.start[i + 1]!;
    ctx.beginPath();
    ctx.moveTo(X(t.ring[s]!), Y(t.ring[s]!));
    for (let k = s + 1; k < e; k++) ctx.lineTo(X(t.ring[k]!), Y(t.ring[k]!));
    ctx.closePath();
    const st = p.status ? p.status[i]! : 0;
    const col = p.color ? p.color[i] : null;
    if (st !== 0 && p.lit) { ctx.fillStyle = "#000"; ctx.fill(); }
    else if (st !== 0 && p.color) { ctx.fillStyle = "#000"; ctx.fill(); }
    else {
      ctx.fillStyle = col ?? flat;
      ctx.fill();
      if (p.lit && col) { // light-on progress: unlit cells are the flat colour
        const u = p.lit[i]!;
        if (u > 0 && u < 1) { ctx.globalAlpha = p.alpha * u; ctx.fillStyle = col; ctx.fill(); ctx.globalAlpha = p.alpha; }
      }
    }
    if (p.hatch > 0 && p.status && (st === 1 || st === 2)) {
      ctx.globalAlpha = p.alpha * p.hatch;
      ctx.fillStyle = pattern(ctx, st === 1 ? "sparse" : "cross", p.dpr);
      ctx.fill();
      ctx.globalAlpha = p.alpha;
    } else if (p.hatch > 0 && p.wide && p.wide[i] && st === 0) {
      ctx.globalAlpha = p.alpha * p.hatch;
      ctx.fillStyle = pattern(ctx, "wide", p.dpr);
      ctx.fill();
      ctx.globalAlpha = p.alpha;
    }
  }
  // county seams: a dip in light (14% black over 1px), never a line
  if (p.seamCounty > 0) {
    ctx.beginPath();
    for (let i = 0; i < n; i++) {
      const s = t.start[i]!, e = t.start[i + 1]!;
      ctx.moveTo(X(t.ring[s]!), Y(t.ring[s]!));
      for (let k = s + 1; k < e; k++) ctx.lineTo(X(t.ring[k]!), Y(t.ring[k]!));
      ctx.closePath();
    }
    ctx.strokeStyle = `rgba(0,0,0,${0.14 * p.seamCounty * (R < 300 ? 0.75 : 1)})`;
    ctx.lineWidth = R < 300 ? 0.75 : 1;
    ctx.stroke();
  }
  // state seams: an absence of light (black gaps), regions heavier first
  const rw = R < 300 ? 1.5 : 2;
  if (p.seamRegion > 0) {
    const re = prep.regionEdges[p.w];
    ctx.beginPath();
    for (let k = 0; k < re.length; k += 4) { ctx.moveTo(cx + re[k]! * R, cy - re[k + 1]! * R); ctx.lineTo(cx + re[k + 2]! * R, cy - re[k + 3]! * R); }
    ctx.strokeStyle = `rgba(0,0,0,${p.seamRegion})`; ctx.lineWidth = rw + 1.5; ctx.lineCap = "round"; ctx.stroke();
  }
  if (p.seamState > 0) {
    const L = prep.layout, sx = L.stateX[p.w], sy = L.stateY[p.w];
    ctx.beginPath();
    for (let s = 0; s < 51; s++) {
      const a = L.stateStart[s]!, b = L.stateStart[s + 1]!;
      for (let k = a; k < b; k++) {
        const v = L.stateRing[k]!;
        const x = cx + sx[v]! * R, y = cy - sy[v]! * R;
        if (k === a) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.closePath();
    }
    ctx.strokeStyle = `rgba(0,0,0,${p.seamState})`; ctx.lineWidth = rw; ctx.lineJoin = "round"; ctx.stroke();
  }
  // lamp: one luminous body, light from the upper left, falling to 68% at the far rim
  ctx.save();
  ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.clip();
  const g = ctx.createRadialGradient(cx - 0.24 * R, cy - 0.28 * R, 0, cx - 0.24 * R, cy - 0.28 * R, 1.55 * R);
  g.addColorStop(0, "rgba(0,0,0,0)"); g.addColorStop(1, "rgba(0,0,0,0.32)");
  ctx.fillStyle = g; ctx.fillRect(cx - R, cy - R, 2 * R, 2 * R);
  ctx.restore();
  ctx.globalAlpha = 1;
}

export const cellColors = (pos: Float32Array, status: Uint8Array, ramp: Ramp = VIOLET): (string | null)[] =>
  Array.from(pos, (v, i) => (status[i] === 0 ? rampCss(ramp, v / 10) : null));
