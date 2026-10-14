/** The one store the Tissue, caption, legend, ledger, inspector and URL derive from (VISUAL_DESIGN, THE SLIDE "Cross-filter contract"). */
import { store } from "../state/store";
import type { Weighting } from "../model/layout";

export type DType = "crude" | "age_adjusted";
export type Dim =
  | { kind: "none" }
  | { kind: "state"; abbr: string }
  | { kind: "wide" }
  | { kind: "shrink" }
  | { kind: "movers" }
  | { kind: "agree"; b: string };
export interface WardState { c: number; occupancy: number; surge: number; los: number }
export interface View {
  measure: string; type: DType; weight: Weighting; values: "raw" | "smoothed";
  surface: "tissue" | "beds"; dim: Dim;
  /** global opacity of the Tissue (S02 backdrop 0.2, S06 ward 0.12) */ alpha: number;
  ward: WardState | null; selected: number | null;
  /** performance.now() at which S08's echo started, or 0 */ echoStart: number;
}
export const HERO_MEASURE = "GHLTH";
export const DEFAULT_VIEW: View = { measure: HERO_MEASURE, type: "crude", weight: "PEOPLE", values: "raw", surface: "tissue", dim: { kind: "none" }, alpha: 1, ward: null, selected: null, echoStart: 0 };
export const view = store<View>({ ...DEFAULT_VIEW });
/** idempotent: scenes re-apply their state on every progress tick, so an unchanged value must not notify */
export function setView(p: Partial<View>) {
  const cur = view.get() as unknown as Record<string, unknown>;
  for (const k of Object.keys(p)) {
    const a = cur[k], b = (p as Record<string, unknown>)[k];
    if (a !== b && JSON.stringify(a) !== JSON.stringify(b)) { view.set(p); return; }
  }
}

/** forbidden pair (VISUAL_DESIGN "Honesty rules" 2): counts of people use crude only */
export const typeAllowed = (weight: Weighting, type: DType) => !(weight === "PEOPLE" && type === "age_adjusted");
/** a weight change that would create the forbidden pair also resets the type */
export const withWeight = (v: View, weight: Weighting): Partial<View> => ({ weight, type: typeAllowed(weight, v.type) ? v.type : "crude" });
