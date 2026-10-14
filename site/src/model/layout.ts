/** Decoder for disc_layout.json + disc_layout.bin (DR-1). Unit disc, R = 1, x right, y up. */
export interface SectionSpec { name: string; dtype: "int16" | "uint8" | "uint16"; count: number; offset: number }
export interface LayoutMeta {
  cells: number; coordinate_scale: number; sections: SectionSpec[];
  states: { abbr: string; fips: string; cells: number; region: number; label_people: [number, number]; label_places: [number, number] }[];
  metrics: Record<"PEOPLE" | "PLACES", { max_rel_err_key_cells: number; total_misallocation: number; area_ratio_sum: number }>;
}
export type Weighting = "PEOPLE" | "PLACES";
export interface Tess {
  /** vertex coordinates, unit disc */ x: Float32Array; y: Float32Array;
  /** per cell: first index into `ring` and vertex count */ start: Uint32Array; n: Uint8Array;
  /** vertex ids of every cell, CCW */ ring: Uint32Array;
  /** per cell: first index into `tri` (corner positions, 3 per triangle) */ triStart: Uint32Array; triN: Uint8Array; tri: Uint8Array;
  /** 0 county, 1 state, 2 rim, per vertex */ seam: Uint8Array;
}
export interface Layout {
  meta: LayoutMeta; PEOPLE: Tess; PLACES: Tess; cellState: Uint8Array;
  /** state outlines: CSR offsets into ring ids, then per-weighting coordinates */
  stateStart: Uint16Array; stateRing: Uint32Array; stateX: Record<Weighting, Float32Array>; stateY: Record<Weighting, Float32Array>;
}

const SIZE = { int16: 2, uint16: 2, uint8: 1 } as const;
function raw(buf: ArrayBuffer, s: SectionSpec): Int16Array | Uint16Array | Uint8Array {
  const bytes = s.count * SIZE[s.dtype];
  const slice = buf.slice(s.offset, s.offset + bytes);
  return s.dtype === "int16" ? new Int16Array(slice) : s.dtype === "uint16" ? new Uint16Array(slice) : new Uint8Array(slice);
}
/** running sum with int16 wraparound (the contract's "delta, wraps mod 65536") */
function unDelta(a: Int16Array): Int32Array {
  const o = new Int32Array(a.length);
  let v = 0;
  for (let i = 0; i < a.length; i++) { v = (v + a[i]!) << 16 >> 16; o[i] = v; }
  return o;
}
/** same, but ids are unsigned positions into a vertex array (wraps mod 65536, then read as uint16) */
function unDeltaIds(a: Int16Array): Uint32Array {
  const o = new Uint32Array(a.length);
  let v = 0;
  for (let i = 0; i < a.length; i++) { v = (v + a[i]!) & 0xffff; o[i] = v; }
  return o;
}

export function decodeLayout(meta: LayoutMeta, buf: ArrayBuffer): Layout {
  const by = new Map(meta.sections.map((s) => [s.name, s]));
  const get = (n: string) => { const s = by.get(n); if (!s) throw new Error(`layout section ${n} missing`); return raw(buf, s); };
  const sc = 1 / meta.coordinate_scale;
  const tess = (w: "places" | "people"): Tess => {
    const x = unDelta(get(`${w}_x`) as Int16Array), y = unDelta(get(`${w}_y`) as Int16Array);
    const n = get(`${w}_cell_n`) as Uint8Array;
    const ring = unDeltaIds(get(`${w}_cell_v`) as Int16Array);
    const triN = get(`${w}_tri_n`) as Uint8Array;
    const start = new Uint32Array(n.length + 1), triStart = new Uint32Array(n.length + 1);
    for (let i = 0; i < n.length; i++) { start[i + 1] = start[i]! + n[i]!; triStart[i + 1] = triStart[i]! + triN[i]! * 3; }
    return {
      x: Float32Array.from(x, (v) => v * sc), y: Float32Array.from(y, (v) => v * sc),
      start, n, ring, triStart, triN, tri: get(`${w}_tri`) as Uint8Array, seam: get(`${w}_vertex_seam`) as Uint8Array,
    };
  };
  const sx = (n: string) => Float32Array.from(unDelta(get(n) as Int16Array), (v) => v * sc);
  return {
    meta, PLACES: tess("places"), PEOPLE: tess("people"), cellState: get("cell_state") as Uint8Array,
    stateStart: get("state_ring_start") as Uint16Array, stateRing: unDeltaIds(get("state_ring_v") as Int16Array),
    stateX: { PLACES: sx("state_places_x"), PEOPLE: sx("state_people_x") },
    stateY: { PLACES: sx("state_places_y"), PEOPLE: sx("state_people_y") },
  };
}

/** Area of cell i in the unit disc (shoelace; CCW is positive). */
export function cellArea(t: Tess, i: number): number {
  let a = 0;
  const s = t.start[i]!, e = t.start[i + 1]!;
  for (let k = s; k < e; k++) {
    const p = t.ring[k]!, q = t.ring[k + 1 < e ? k + 1 : s]!;
    a += t.x[p]! * t.y[q]! - t.x[q]! * t.y[p]!;
  }
  return a / 2;
}
