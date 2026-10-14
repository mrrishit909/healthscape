/** All artifacts S00/S01 need, loaded once with real byte-free states: initial, loading, ready, error + RETRY. */
import { useSyncExternalStore } from "react";
import { fetchJson, dataUrl, LoadError } from "../data/loader";
import { decodeLayout, type Layout, type LayoutMeta } from "../model/layout";
import { decodeLens, type Lens, type LensFile } from "../model/lens";
import { prepare, type TissuePrep } from "../graphics/tissue";

export interface Counties { n: number; fips: string[]; name: string[]; state: string[]; pop18_places: number[]; pop_class: number[]; beds_total: number[]; beds_per_1000: number[]; beds_status: number[]; hospitals: number[] }
export interface MeasureInfo {
  id: string; label: string; short_label: string; polarity: string; category: string; unit: string; year: number;
  wide_ci: { crude: number; age_adjusted: number }; ci_width_median: { crude: number; age_adjusted: number };
  eb: { crude: { mean_shrinkage: number; max_shrinkage: number }; age_adjusted: { mean_shrinkage: number; max_shrinkage: number } };
  n_published: { crude: number }; n_not_published: { crude: number }; n_suppressed: { crude: number };
  states_not_published: string[]; distribution: { crude: { deciles: number[]; min: number; max: number } };
}
export interface Meta { caveats: Record<string, string>; thresholds: { wide_ci_factor: number }; sources: { id: string; attribution: string; name: string }[] }
export interface Facts { facts: Record<string, { value: number }>; records: Record<string, { value: unknown; note?: string }> }
export interface Data {
  layout: Layout; prep: TissuePrep; counties: Counties; meta: Meta; facts: Facts;
  measure: MeasureInfo; measures: MeasureInfo[]; nMeasures: number; lensFile: LensFile; lens: Lens;
  /** derived ledger of absence */
  ledger: { published: number; notPublished: number; suppressed: number; wide: number; states: string[]; adultsNotPublishedM: number; suppressedNames: string[] };
}
export type DataState =
  | { status: "initial" }
  | { status: "loading"; file: string }
  | { status: "ready"; data: Data }
  | { status: "error"; file: string; reason: string };

let state: DataState = { status: "initial" };
const ls = new Set<() => void>();
const set = (s: DataState) => { state = s; ls.forEach((l) => l()); };
const guardObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null;

async function binary(file: string): Promise<ArrayBuffer> {
  let res: Response;
  try { res = await fetch(dataUrl(file)); } catch { throw new LoadError("NETWORK ERROR"); }
  if (!res.ok) throw new LoadError(`HTTP ${res.status}`);
  return res.arrayBuffer();
}
const noop = () => {};
async function json<T>(file: string): Promise<T> {
  set({ status: "loading", file });
  const v = await fetchJson(dataUrl(file), noop);
  if (!guardObj(v)) throw new LoadError("FAILED ITS CHECKS");
  return v as T;
}

export const HERO = "GHLTH";
export async function load() {
  if (state.status === "loading" || state.status === "ready") return;
  let file = "";
  try {
    set({ status: "loading", file: "disc_layout.json" });
    file = "disc_layout.json";
    const [lm, lb] = await Promise.all([json<LayoutMeta>("disc_layout.json"), binary("disc_layout.bin").catch((e) => { file = "disc_layout.bin"; throw e; })]);
    const layout = decodeLayout(lm, lb);
    const prep = prepare(layout);
    file = "counties.json"; const counties = await json<Counties>("counties.json");
    file = "meta.json"; const meta = await json<Meta>("meta.json");
    file = "facts.json"; const facts = await json<Facts>("facts.json");
    file = "measures.json"; const ms = (await json<{ measures: MeasureInfo[] }>("measures.json")).measures;
    const measure = ms.find((m) => m.id === HERO);
    if (!measure) throw new LoadError("FAILED ITS CHECKS");
    file = `lens/${HERO}.json`; const lensFile = await json<LensFile>(`lens/${HERO}.json`);
    if (lensFile.n !== layout.meta.cells || counties.n !== layout.meta.cells) throw new LoadError("FAILED ITS CHECKS");
    const lens = decodeLens(lensFile, "crude");
    let pub = 0, np = 0, su = 0, wide = 0, adults = 0;
    const names: string[] = [];
    for (let i = 0; i < lens.n; i++) {
      if (lens.status[i] === 0) { pub++; if (lens.wide[i]) wide++; }
      else if (lens.status[i] === 1) { np++; adults += counties.pop18_places[i]!; }
      else { su++; names.push(`${counties.name[i]!.toUpperCase()}, ${counties.state[i]}`); }
    }
    set({ status: "ready", data: { layout, prep, counties, meta, facts, measure, lensFile, lens, measures: ms, nMeasures: ms.length, ledger: { published: pub, notPublished: np, suppressed: su, wide, states: measure.states_not_published, adultsNotPublishedM: adults / 1e6, suppressedNames: names } } });
  } catch (e) {
    set({ status: "error", file, reason: e instanceof LoadError ? e.message : "UNEXPECTED ERROR" });
  }
}
export const retry = () => { if (state.status === "error") { state = { status: "initial" }; void load(); } };
export const useData = () => useSyncExternalStore((l) => { ls.add(l); return () => void ls.delete(l); }, () => state, () => state);
export const getData = () => state;
