import { useSyncExternalStore } from "react";
import { view, type View } from "../app/view";
import { useData } from "../app/data";
import { lensReady, useLens, type LensPair } from "../app/lenses";
import type { MeasureInfo, Data } from "../app/data";

/** The scene-side read of the one store: view + the data + the lens of the lit measure. */
export function useMeasureView(): { v: View; d: Data | null; m: MeasureInfo | null; pair: LensPair | null } {
  const v = useSyncExternalStore(view.subscribe, view.get, view.get);
  const ds = useData();
  const d = ds.status === "ready" ? ds.data : null;
  const pair = lensReady(useLens(d ? v.measure : null));
  const m = d?.measures.find((x) => x.id === v.measure) ?? null;
  return { v, d, m, pair };
}
