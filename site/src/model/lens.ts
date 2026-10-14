/** Decoder for lens/<MEASURE>.json (DR-3): value, wide_ci, EB delta and shrinkage as base64 typed arrays. */
export type DataType = "crude" | "age_adjusted";
export interface LensType { deciles: number[]; value: string; wide_ci: string; eb_delta: string; eb_shrinkage: string; min?: number; max?: number }
export interface LensFile { measure_id: string; n: number; year: number; crude: LensType; age_adjusted: LensType }
export const NOT_PUBLISHED = 65535, SUPPRESSED = 65534;
export type Status = "ok" | "not_published" | "suppressed";

export interface Lens {
  n: number;
  /** tenths of a percent; NOT_PUBLISHED / SUPPRESSED sentinels kept */ value: Uint16Array;
  status: Uint8Array; // 0 ok, 1 not_published (status 2 in the source), 2 suppressed (status 1)
  wide: Uint8Array;
  /** smoothed value, percent, NaN where unpublished */ smoothed: Float32Array;
  shrinkage: Float32Array;
}

function b64(s: string): Uint8Array {
  const bin = atob(s);
  const o = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) o[i] = bin.charCodeAt(i);
  return o;
}
/** byte-plane split: all low bytes, then all high bytes */
function planes16(b: Uint8Array, n: number): Uint16Array {
  const o = new Uint16Array(n);
  for (let i = 0; i < n; i++) o[i] = b[i]! | (b[n + i]! << 8);
  return o;
}

export function decodeLens(f: LensFile, type: DataType): Lens {
  const t = f[type], n = f.n;
  const value = planes16(b64(t.value), n);
  const wideBits = b64(t.wide_ci);
  const d = planes16(b64(t.eb_delta), n);
  const sh = b64(t.eb_shrinkage);
  const status = new Uint8Array(n), wide = new Uint8Array(n);
  const smoothed = new Float32Array(n), shrinkage = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const v = value[i]!;
    status[i] = v === NOT_PUBLISHED ? 1 : v === SUPPRESSED ? 2 : 0;
    wide[i] = (wideBits[i >> 3]! >> (i & 7)) & 1;
    if (status[i] === 0) {
      smoothed[i] = v / 10 + ((d[i]! << 16) >> 16) / 100;
      shrinkage[i] = sh[i]! / 254;
    } else { smoothed[i] = NaN; shrinkage[i] = 0; }
  }
  return { n, value, status, wide, smoothed, shrinkage };
}

/** position 0..10 of a value (percent) on the type's decile knots [min, d1..d9, max] (lens "encoding") */
export function decilePos(v: number, knots: number[]): number {
  if (v <= knots[0]!) return 0;
  for (let i = 1; i < knots.length; i++) {
    if (v <= knots[i]!) { const a = knots[i - 1]!, b = knots[i]!; return i - 1 + (b === a ? 0 : (v - a) / (b - a)); }
  }
  return 10;
}
