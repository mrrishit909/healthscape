/** Artifact specs for the scenes (one store per file). Guards are the trust boundary: shape only, values are checked by tests. */
import type { ArtifactSpec } from "../data/loader";

const obj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null;
const spec = <T,>(file: string): ArtifactSpec<T> => ({ file, guard: (v): v is T => obj(v) });

export interface Reconciliation {
  join_ledger: { places_locations: number; places_county_locations: number; matched_places_pep: number; matched_places_boundary: number };
  pos_bed_ledger: { in_scope_beds: number; in_scope_hospitals: number; assigned_to_county_beds: number; unassigned_beds: number };
  not_published_ledger: { counties: number; states: string[] };
  suppression_ledger: { locations: string[]; footnote: string; population: number };
}
export interface Pair { a: string; b: string; rho: number; n: number; concordant: number; median_a: number; median_b: number; role: string; share_concordant: number }
export interface Correlations {
  not_causal: string; model_inputs_caveat: string; s05_floor_n: number; concordance_rule: string;
  s05_pairs: Record<"crude" | "age_adjusted", Pair[]>;
}
export interface WeekStrip {
  abbr: string[]; beds: number[][]; pct_occupied_tenths: (number | null)[][]; weeks: string[];
  breaks: { date: string; in_window: boolean; label: string; week_index: number | null }[]; default_state: string; default_state_basis: string; note: string;
}
export interface CapacityModel {
  controls: Record<"c" | "los_days" | "occupancy" | "surge", { min: number; max: number; step: number; default: number }>;
  defaults: { c: number; los_days: number; occupancy: number; surge: number };
  presets: { id: string; c: number; label: string }[];
  no_individual_advice: string; scale_note: string; limitations: string[]; selfcheck_vector_ids: string[];
}
export interface States { abbr: string[]; name: string[]; rollup_note: string }

export const RECON = spec<Reconciliation>("reconciliation.json");
export const CORR = spec<Correlations>("correlations.json");
export const WEEK = spec<WeekStrip>("week_strip.json");
export const CAPACITY = spec<CapacityModel>("capacity_model.json");
export const STATES = spec<States>("states.json");
export interface Estimate { crude: EstType; age_adjusted: EstType }
export interface EstType { value: (number | null)[]; low: (number | null)[]; high: (number | null)[]; rank_pct: (number | null)[]; status: number[]; eb: { smoothed: (number | null)[]; shrinkage: (number | null)[] } }
export const estimateSpec = (id: string): ArtifactSpec<Estimate> => spec<Estimate>(`estimates/${id}.json`);
