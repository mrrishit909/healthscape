/** Pure selectors: view + lenses + counties -> per-cell colour and status. Tested for the cross-filter invariants. */
import type { LensPair } from "../app/lenses";
import { decilePos } from "../model/lens";
import { AQUA, VIOLET, rampCss } from "./palette";
import type { View } from "../app/view";

export interface CellsInput {
  n: number;
  beds_total: number[]; beds_per_1000: number[]; beds_status: number[]; fips: string[]; state: string[];
  bedsDeciles: number[]; movers: Set<string>;
}
export interface CellStyle {
  /** css colour per cell, null = not lit */ colors: (string | null)[];
  /** 0 lit, 1 sparse hatch (not in release), 2 cross-hatch (suppressed), 3 blank (a real zero) */ status: Uint8Array;
  /** wide-interval flag (hatched, still lit) */ wide: Uint8Array;
  /** decile position 0..10 of each lit cell, NaN otherwise (the invariant the tests check) */ pos: Float64Array;
}

const brightness = (k: number) => Math.min(1, Math.max(0, k));

export function cellStyle(v: View, a: LensPair | null, b: LensPair | null, c: CellsInput): CellStyle {
  const n = c.n;
  const colors: (string | null)[] = new Array(n).fill(null);
  const status = new Uint8Array(n), wide = new Uint8Array(n), pos = new Float64Array(n).fill(NaN);
  if (v.surface === "beds") {
    const knots = [0, ...c.bedsDeciles, Math.max(...c.beds_per_1000, c.bedsDeciles[c.bedsDeciles.length - 1]! + 1)];
    for (let i = 0; i < n; i++) {
      if (c.beds_status[i] === 1) { status[i] = 1; continue; }
      if (c.beds_total[i] === 0) { status[i] = 3; continue; }
      const p = decilePos(c.beds_per_1000[i]!, knots);
      pos[i] = p; colors[i] = rampCss(VIOLET, p / 10);
    }
    return { colors, status, wide, pos };
  }
  if (!a) { status.fill(1); return { colors, status, wide, pos }; }
  const t = v.type, lens = a[t], knots = a.knots[t];
  const ramp = v.values === "smoothed" ? AQUA : VIOLET;
  const lb = v.dim.kind === "agree" && b ? b[t] : null;
  const dimKind = v.dim.kind === "agree" && !lb ? "none" : v.dim.kind;
  const kb = b?.knots[t];
  // medians for the agreement view: the decile 5 knot (index 5 of [min, d1..d9, max]) is the median
  const medA = knots[5]!, medB = kb ? kb[5]! : 0;
  let shLo = 0, shHi = 1;
  if (dimKind === "shrink") {
    const s: number[] = [];
    for (let i = 0; i < n; i++) if (lens.status[i] === 0) s.push(lens.shrinkage[i]!);
    s.sort((x, y) => x - y);
    shLo = s[Math.floor(s.length / 2)] ?? 0; shHi = s[Math.floor(s.length * 0.9)] ?? 1;
  }
  for (let i = 0; i < n; i++) {
    const st = lens.status[i]!;
    if (st !== 0) { status[i] = st; continue; }
    if (lb && lb.status[i] !== 0) { status[i] = lb.status[i]!; continue; }
    wide[i] = lens.wide[i]!;
    const val = v.values === "smoothed" ? lens.smoothed[i]! : lens.value[i]! / 10;
    let p = decilePos(val, knots), k = 1;
    switch (dimKind) {
      case "state": k = v.dim.kind === "state" && c.state[i] === v.dim.abbr ? 1 : 0.2; break;
      case "wide": k = wide[i] ? 1 : 0.6; break;
      case "shrink": k = lens.shrinkage[i]! >= shHi ? 1 : lens.shrinkage[i]! <= shLo ? 0.25 : 0.25 + 0.75 * ((lens.shrinkage[i]! - shLo) / Math.max(1e-9, shHi - shLo)); break;
      case "movers": k = c.movers.has(c.fips[i]!) ? 1 : 0.3; break;
      case "agree": {
        const above = lens.value[i]! / 10 > medA, aboveB = lb!.value[i]! / 10 > medB;
        p = above === aboveB ? 8.3 : 1.7; // violet stop 6 and stop 2 (VISUAL_DESIGN S05)
        break;
      }
      default: break;
    }
    pos[i] = p;
    colors[i] = rampCss(ramp, p / 10, brightness(k));
  }
  return { colors, status, wide, pos };
}

/** the ledger counts a view must show (equal to measures[] for that measure and type) */
export function ledgerCounts(lens: { status: Uint8Array; wide: Uint8Array }) {
  let ok = 0, np = 0, su = 0, wd = 0;
  for (let i = 0; i < lens.status.length; i++) {
    if (lens.status[i] === 0) { ok++; if (lens.wide[i]) wd++; } else if (lens.status[i] === 1) np++; else su++;
  }
  return { published: ok, notPublished: np, suppressed: su, wide: wd };
}
