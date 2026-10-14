/** Per-measure lens files, loaded on demand (DR-3) and decoded once for both types. */
import { useSyncExternalStore } from "react";
import { dataUrl, fetchJson, LoadError } from "../data/loader";
import { decodeLens, type Lens, type LensFile } from "../model/lens";
import type { DType } from "./view";

export interface LensPair { id: string; file: LensFile; crude: Lens; age_adjusted: Lens; knots: Record<DType, number[]> }
type Entry = { status: "loading" } | { status: "error"; reason: string } | { status: "ready"; pair: LensPair };

const entries = new Map<string, Entry>();
const ls = new Set<() => void>();
let ver = 0;
const bump = () => { ver++; ls.forEach((l) => l()); };

export async function requestLens(id: string): Promise<void> {
  const cur = entries.get(id);
  if (cur && cur.status !== "error") return;
  entries.set(id, { status: "loading" });
  bump();
  try {
    const f = (await fetchJson(dataUrl(`lens/${id}.json`), () => {})) as LensFile;
    if (!f || f.n !== 3144 || !f.crude || !f.age_adjusted) throw new LoadError("FAILED ITS CHECKS");
    const knots = (t: DType) => [f[t].min!, ...f[t].deciles, f[t].max!];
    entries.set(id, { status: "ready", pair: { id, file: f, crude: decodeLens(f, "crude"), age_adjusted: decodeLens(f, "age_adjusted"), knots: { crude: knots("crude"), age_adjusted: knots("age_adjusted") } } });
  } catch (e) {
    entries.set(id, { status: "error", reason: e instanceof LoadError ? e.message : "UNEXPECTED ERROR" });
  }
  bump();
}
export const retryLens = (id: string) => { if (entries.get(id)?.status === "error") { entries.delete(id); void requestLens(id); } };
export const peekLens = (id: string | null | undefined): Entry | null => (id ? entries.get(id) ?? null : null);

/** subscribe to the cache; returns the entry for `id` (starting the request) */
export function useLens(id: string | null | undefined): Entry | null {
  useSyncExternalStore((l) => { ls.add(l); return () => void ls.delete(l); }, () => ver, () => ver);
  if (id && !entries.has(id)) queueMicrotask(() => void requestLens(id));
  return peekLens(id);
}
export const lensReady = (e: Entry | null): LensPair | null => (e && e.status === "ready" ? e.pair : null);
