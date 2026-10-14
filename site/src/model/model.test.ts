import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { decodeLayout, cellArea, type LayoutMeta } from "./layout";
import { decodeLens, decilePos, NOT_PUBLISHED, SUPPRESSED, type LensFile } from "./lens";
import { queue } from "./erlang";

const D = join(__dirname, "../../public/data");
const json = <T,>(f: string) => JSON.parse(readFileSync(join(D, f), "utf8")) as T;
const bin = readFileSync(join(D, "disc_layout.bin"));
const meta = json<LayoutMeta>("disc_layout.json");
const layout = decodeLayout(meta, bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength));
const counties = json<{ n: number; fips: string[]; pop18_places: number[]; state: string[] }>("counties.json");

describe("disc layout (DR-1)", () => {
  it("has one cell per county in counties.json order", () => {
    expect(meta.cells).toBe(3144);
    expect(counties.n).toBe(3144);
    expect(layout.PEOPLE.n.length).toBe(3144);
    expect(layout.PLACES.n.length).toBe(3144);
    expect(layout.cellState.length).toBe(3144);
  });
  it("PLACES: every county has the same area, within the published error, and the cells tile the disc", () => {
    const t = layout.PLACES;
    let sum = 0, worst = 0;
    const target = Math.PI / 3144;
    for (let i = 0; i < 3144; i++) {
      const a = cellArea(t, i);
      expect(a).toBeGreaterThan(0); // CCW, no folds
      sum += a;
      worst = Math.max(worst, Math.abs(a / target - 1));
    }
    expect(sum / Math.PI).toBeGreaterThan(0.9998); // a 648-gon inscribed in the unit circle
    expect(sum / Math.PI).toBeLessThan(1.0001);
    expect(worst).toBeLessThan(meta.metrics.PLACES.max_rel_err_key_cells + 5e-4);
  });
  it("PEOPLE: area is proportional to adults (key cells within 1%), no folded cell", () => {
    const t = layout.PEOPLE;
    const total = counties.pop18_places.reduce((a, b) => a + b, 0);
    expect(total).toBe(262_083_034); // the design's arithmetic check (VISUAL_DESIGN 3.3)
    let sum = 0, worst = 0, mis = 0;
    for (let i = 0; i < 3144; i++) {
      const a = cellArea(t, i);
      expect(a).toBeGreaterThan(0);
      sum += a;
      const share = counties.pop18_places[i]! / total;
      const f = a / Math.PI;
      if (share > 1e-5 * 1.5) worst = Math.max(worst, Math.abs(f / share - 1));
      mis += Math.abs(f - share);
    }
    expect(sum / Math.PI).toBeGreaterThan(0.9998);
    expect(worst).toBeLessThan(0.01);
    expect(mis / 2).toBeLessThan(0.002); // 0.09% published; allow float32 and floor cells
  });
  it("matches the published area-ratio sums", () => {
    for (const w of ["PEOPLE", "PLACES"] as const) {
      let s = 0;
      for (let i = 0; i < 3144; i++) s += cellArea(layout[w], i);
      expect(s / Math.PI).toBeCloseTo(meta.metrics[w].area_ratio_sum, 3);
    }
  });
  it("every cell has triangles covering exactly its area", () => {
    for (const w of ["PEOPLE", "PLACES"] as const) {
      const t = layout[w];
      for (const i of [0, 1, 1500, 3143]) {
        let a = 0;
        const v = t.start[i]!;
        for (let k = t.triStart[i]!; k < t.triStart[i + 1]!; k += 3) {
          const p = t.ring[v + t.tri[k]!]!, q = t.ring[v + t.tri[k + 1]!]!, r = t.ring[v + t.tri[k + 2]!]!;
          a += ((t.x[q]! - t.x[p]!) * (t.y[r]! - t.y[p]!) - (t.x[r]! - t.x[p]!) * (t.y[q]! - t.y[p]!)) / 2;
        }
        expect(a / cellArea(t, i)).toBeCloseTo(1, 4);
      }
    }
  });
  it("51 state territories, state cell counts add up", () => {
    expect(meta.states.length).toBe(51);
    expect(meta.states.reduce((a, s) => a + s.cells, 0)).toBe(3144);
  });
});

describe("lens (DR-3) GHLTH crude", () => {
  const f = json<LensFile>("lens/GHLTH.json");
  const m = json<{ measures: { id: string; n_published: { crude: number }; n_suppressed: { crude: number }; n_not_published: { crude: number }; distribution: { crude: { min: number; max: number; median: number } }; eb: { crude: { mean_shrinkage: number } } }[] }>("measures.json").measures.find((x) => x.id === "GHLTH")!;
  const l = decodeLens(f, "crude");
  it("status counts equal the measure's published counts", () => {
    let ok = 0, np = 0, su = 0;
    for (const s of l.status) { if (s === 0) ok++; else if (s === 1) np++; else su++; }
    expect(ok).toBe(m.n_published.crude);
    expect(np).toBe(m.n_not_published.crude);
    expect(su).toBe(m.n_suppressed.crude);
    expect(NOT_PUBLISHED).toBe(65535); expect(SUPPRESSED).toBe(65534);
  });
  it("value range and median match the published distribution", () => {
    const v: number[] = [];
    for (let i = 0; i < l.n; i++) if (l.status[i] === 0) v.push(l.value[i]! / 10);
    v.sort((a, b) => a - b);
    expect(v[0]).toBe(m.distribution.crude.min);
    expect(v[v.length - 1]).toBe(m.distribution.crude.max);
    expect(v[Math.floor(v.length / 2)]).toBeCloseTo(m.distribution.crude.median, 0);
  });
  it("EB shrinkage mean matches and smoothed values sit inside the data range", () => {
    let s = 0, n = 0;
    for (let i = 0; i < l.n; i++) if (l.status[i] === 0) { s += l.shrinkage[i]!; n++; expect(l.smoothed[i]).toBeGreaterThan(5); expect(l.smoothed[i]).toBeLessThan(60); }
    expect(s / n).toBeCloseTo(m.eb.crude.mean_shrinkage, 2);
  });
  it("Kentucky and Pennsylvania are exactly the unpublished counties", () => {
    const states = new Set<string>();
    for (let i = 0; i < l.n; i++) if (l.status[i] === 1) states.add(counties.state[i]!);
    expect([...states].sort()).toEqual(["KY", "PA"]);
  });
  it("decile position interpolates the knots", () => {
    const t = f.crude, knots = [t.min!, ...t.deciles, t.max!];
    expect(decilePos(t.min!, knots)).toBe(0);
    expect(decilePos(t.max!, knots)).toBe(10);
    expect(decilePos(t.deciles[4]!, knots)).toBeCloseTo(5, 6);
    expect(decilePos((t.deciles[4]! + t.deciles[5]!) / 2, knots)).toBeCloseTo(5.5, 6);
  });
});

describe("Erlang-C queue parity (capacity_test_vectors.json)", () => {
  const v = json<{ tolerance_abs: number; tolerance_rel: number; parity_keys: string[]; vectors: { id: string; inputs: { c: number; lambda_per_day: number; los_days: number }; expected: Record<string, number | boolean | null> }[] }>("capacity_test_vectors.json");
  it("has vectors", () => expect(v.vectors.length).toBeGreaterThan(5));
  for (const vec of v.vectors) {
    it(`reproduces ${vec.id}`, () => {
      const r = queue(vec.inputs) as unknown as Record<string, number | boolean | null>;
      for (const k of v.parity_keys) {
        const e = vec.expected[k], g = r[k];
        if (typeof e === "number" && typeof g === "number") {
          const tol = e === 0 ? v.tolerance_abs : Math.abs(e) * v.tolerance_rel + v.tolerance_abs;
          expect(Math.abs(g - e), `${vec.id}.${k}`).toBeLessThanOrEqual(tol);
        } else expect(g, `${vec.id}.${k}`).toBe(e);
      }
    });
  }
});

import { prepare } from "../graphics/tissue";
describe("tissue preparation", () => {
  const prep = prepare(layout);
  it("finds Census region borders in both weightings", () => {
    expect(prep.regionEdges.PEOPLE.length / 4).toBeGreaterThan(40);
    expect(prep.regionEdges.PLACES.length / 4).toBeGreaterThan(40);
  });
  it("state outlines enclose the disc", () => {
    for (const w of ["PEOPLE", "PLACES"] as const) {
      let tot = 0;
      for (let s = 0; s < 51; s++) {
        const a = layout.stateStart[s]!, b = layout.stateStart[s + 1]!;
        let area = 0;
        for (let k = a; k < b; k++) {
          const p = layout.stateRing[k]!, q = layout.stateRing[k + 1 < b ? k + 1 : a]!;
          area += layout.stateX[w][p]! * layout.stateY[w][q]! - layout.stateX[w][q]! * layout.stateY[w][p]!;
        }
        tot += area / 2;
      }
      expect(tot / Math.PI).toBeGreaterThan(0.99);
      expect(tot / Math.PI).toBeLessThan(1.01);
    }
  });
});
