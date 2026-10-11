"""Generate JSON Schemas (draft 2020-12) for every published artifact into data/contracts/*.schema.json.

Contract-first: the site is designed against these files. Every artifact carries schema_version "v1" and a `tags` map
(field group -> honesty tag). Per-county arrays are aligned to counties.json (index = position in counties.fips).
Crude and age-adjusted prevalence live under separate keys ("crude", "age_adjusted") and are never one field with a type column.
"""
from __future__ import annotations

import json

from pipelines.common import CONTRACTS, MEASURE_IDS, TYPES

N, I, S, B = {"type": "number"}, {"type": "integer"}, {"type": "string"}, {"type": "boolean"}
NN, IN_, SN = {"type": ["number", "null"]}, {"type": ["integer", "null"]}, {"type": ["string", "null"]}
TAG_RE = "^(OBSERVED|DERIVED|PREDICTED|SIMULATED|SYNTHETIC)(/(OBSERVED|DERIVED|PREDICTED|SIMULATED|SYNTHETIC))*$"
TAG = {"type": "string", "pattern": TAG_RE}
TAGS = {"type": "object", "minProperties": 1, "additionalProperties": TAG}
FIPS = {"type": "string", "pattern": "^[0-9]{5}$"}
ST = {"type": "string", "pattern": "^[A-Z]{2}$"}
DATE = {"type": "string", "pattern": "^[0-9]{4}-[0-9]{2}-[0-9]{2}$"}
MID = {"enum": MEASURE_IDS}
RATE_TYPE = {"enum": list(TYPES)}


def arr(item, n=None, lo=None):
    d = {"type": "array", "items": item}
    if n is not None:
        d["minItems"] = d["maxItems"] = n
    elif lo is not None:
        d["minItems"] = lo
    return d


def obj(props: dict, req: list | None = None, extra: bool = True) -> dict:
    return {"type": "object", "properties": props, "required": req if req is not None else list(props), "additionalProperties": extra}


def top(name: str, props: dict, req: list | None = None) -> dict:
    p = {"schema_version": {"const": "v1"}, "tags": TAGS, **props}
    r = ["schema_version", "tags"] + (req if req is not None else list(props))
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": name, **obj(p, r)}


def tv(v=N):
    """A tagged scalar fact: {value, unit, tag, note?}."""
    return obj({"value": v, "unit": S, "tag": TAG, "note": S}, ["value", "unit", "tag"])


NC = 3144  # counties and county-equivalents in the 50 states + DC (PLACES 2025 and PEP 2025 agree)
NSTATE = 51
PER_COUNTY = lambda item: arr(item, NC)  # noqa: E731

SCHEMAS: dict[str, dict] = {}

SCHEMAS["meta"] = top("meta", {
    "pipeline_version": S, "built_at": S, "manifest_sha256": S,
    "sources": arr(obj({"id": S, "name": S, "url": S, "licence": S, "licence_basis": S, "attribution": S, "vintage": S, "retrieved_at": S,
                        "sha256": S, "bytes": I, "rows": I, "tag": TAG, "notes": S}, ["id", "name", "url", "licence", "licence_basis", "vintage", "retrieved_at", "sha256", "bytes", "tag"]), lo=5),
    "tag_legend": obj({t: S for t in ("OBSERVED", "DERIVED", "PREDICTED", "SIMULATED", "SYNTHETIC")}),
    "caveats": obj({"places_model_based": S, "places_no_evaluation": S, "places_verbatim": B, "not_causal": S, "no_individual_advice": S, "ecological": S, "second_smoothing": S}),
    "status_codes": obj({"0": S, "1": S, "2": S}),
    "polarity_note": S,
    "thresholds": obj({"suppressed_below": I, "very_small_below": I, "small_below": I, "wide_ci_factor": N, "nhsn_cutoff": DATE}),
    "counts": obj({"counties": I, "states": I, "measures": I, "measure_year_2023": I, "measure_year_2022": I}),
    "series_breaks": arr(obj({"date": DATE, "label": S})),
    "artifacts": arr(S),
    "tag_chips": obj({k: S for k in ("places_estimate", "places_estimate_age_adjusted", "eb_smoothed", "population", "beds", "nhsn", "rollup", "correlation", "queue", "layout", "geometry")}),
    "absence_reason": obj({"status": {"enum": ["UNVERIFIED", "VERIFIED"]}, "reason": SN, "site_text": S, "dataset_sentence": S, "checked": arr(obj({"url": S, "result": S}))}),
})

SCHEMAS["measures"] = top("measures", {"measures": arr(obj({
    "id": MID, "label": S, "short_label": S, "category_id": S, "category": S, "year": {"enum": [2022, 2023]}, "unit": {"const": "%"},
    "polarity": {"enum": ["higher_is_adverse", "higher_is_beneficial", "neutral"]},
    "n_published": obj({t: I for t in TYPES}), "n_suppressed": obj({t: I for t in TYPES}), "n_not_published": obj({t: I for t in TYPES}),
    "distribution": obj({t: obj({"min": N, "max": N, "median": N, "deciles": arr(N, 9)}) for t in TYPES}),
    "eb": obj({t: obj({"tau": N, "mean_shrinkage": N, "max_shrinkage": N}) for t in TYPES}),
    "states_not_published": arr(ST),
    "wide_ci": obj({t: I for t in TYPES}), "ci_width_median": obj({t: N for t in TYPES}),
}), lo=40)})

COUNTY_ARRAYS = {
    "fips": PER_COUNTY(FIPS), "name": PER_COUNTY(S), "state": PER_COUNTY(ST),
    "lon": PER_COUNTY(N), "lat": PER_COUNTY(N),
    "pop_places": PER_COUNTY(IN_), "pop18_places": PER_COUNTY(IN_),
    "pop_pep2023": PER_COUNTY(I), "pop_pep2025": PER_COUNTY(I), "pop_drift_pct": PER_COUNTY(N),
    "pop_class": PER_COUNTY({"enum": [0, 1, 2, 3]}),
    "beds_general_acute": PER_COUNTY(IN_), "beds_specialty": PER_COUNTY(IN_), "beds_federal_unclassified": PER_COUNTY(IN_),
    "beds_total": PER_COUNTY(IN_), "beds_certified": PER_COUNTY(IN_), "hospitals": PER_COUNTY(IN_),
    "beds_per_1000": PER_COUNTY(NN), "beds_general_acute_per_1000": PER_COUNTY(NN), "beds_status": PER_COUNTY({"enum": [0, 1]}),
}
SCHEMAS["counties"] = top("counties", {
    "n": {"const": NC}, "order": {"const": "fips ascending; every per-county array in every artifact uses this index"},
    "pop_class_legend": obj({"0": S, "1": S, "2": S, "3": S}),
    "beds_status_legend": obj({"0": S, "1": S}),
    "beds_per_1000_denominator": S,
    **COUNTY_ARRAYS,
}, req=["n", "order", "pop_class_legend", "beds_status_legend", "beds_per_1000_denominator", *COUNTY_ARRAYS])

_ser = lambda: obj({  # noqa: E731
    "value": PER_COUNTY(NN), "low": PER_COUNTY(NN), "high": PER_COUNTY(NN), "status": PER_COUNTY({"enum": [0, 1, 2]}),
    "wide_ci": PER_COUNTY({"enum": [0, 1]}),
    "eb": obj({"smoothed": PER_COUNTY(NN), "shrinkage": PER_COUNTY(NN), "sd": PER_COUNTY(NN)}),
    "tau2": N, "prior": {"const": "state_weighted_mean"}, "rank_pct": PER_COUNTY(NN)})
SCHEMAS["estimate"] = top("estimate", {
    "measure_id": MID, "year": {"enum": [2022, 2023]}, "unit": {"const": "%"},
    "crude": _ser(), "age_adjusted": _ser(),
}, req=["measure_id", "year", "unit", "crude", "age_adjusted"])

_roll = lambda: obj({"value": arr(NN, NSTATE), "coverage": arr(N, NSTATE)})  # noqa: E731
SCHEMAS["states"] = top("states", {
    "n": {"const": NSTATE},
    "abbr": arr(ST, NSTATE), "fips": arr({"type": "string", "pattern": "^[0-9]{2}$"}, NSTATE), "name": arr(S, NSTATE),
    "counties": arr(I, NSTATE), "pop_pep2025": arr(I, NSTATE), "pop_places": arr(I, NSTATE),
    "hospitals": arr(I, NSTATE), "beds_total": arr(I, NSTATE), "beds_general_acute": arr(I, NSTATE), "beds_specialty": arr(I, NSTATE),
    "beds_federal_unclassified": arr(I, NSTATE), "beds_certified": arr(I, NSTATE),
    "beds_assigned_to_county": arr(I, NSTATE), "beds_unassigned_to_county": arr(I, NSTATE),
    "beds_per_1000": arr(N, NSTATE), "beds_general_acute_per_1000": arr(N, NSTATE),
    "beds_per_1000_denominator": S,
    "nhsn": obj({"week": DATE, "beds": arr(IN_, NSTATE), "occupied": arr(IN_, NSTATE), "pct_occupied": arr(NN, NSTATE), "icu_beds": arr(IN_, NSTATE),
                 "icu_occupied": arr(IN_, NSTATE), "hospitals_reporting_beds": arr(IN_, NSTATE), "pos_to_nhsn_beds_ratio": arr(NN, NSTATE)}),
    "rollup_measure_ids": arr(MID, 40),
    "rollup": obj({"crude": obj({m: _roll() for m in MEASURE_IDS}), "age_adjusted_wmean": obj({m: _roll() for m in MEASURE_IDS})}),
    "rollup_weight": S, "rollup_note": S, "rollup_note_required_with": arr(S, lo=1),
})

SCHEMAS["capacity_series"] = top("capacity_series", {
    "source": S, "cutoff": DATE, "regions": arr(S, lo=52), "weeks": arr(DATE, lo=100),
    "periods": arr(obj({"start": DATE, "end": SN, "label": S, "reporting": {"enum": ["mandated", "voluntary"]}})),
    "series": obj({k: arr(arr(IN_)) for k in ("beds", "occupied", "icu_beds", "icu_occupied", "hospitals_reporting_beds")}),
    "dropped_geographies": arr(S), "definition_note": S,
})

CHECK = obj({"id": S, "description": S, "kind": {"enum": ["exact", "approximate", "drift", "coverage"]}, "passed": B, "expected": {}, "observed": {}, "tolerance": {}, "detail": S},
            ["id", "description", "kind", "passed", "detail"])
SCHEMAS["reconciliation"] = top("reconciliation", {
    "checks": arr(CHECK, lo=10), "all_passed": B,
    "join_ledger": obj({k: I for k in ("places_locations", "places_county_locations", "pep_counties", "boundary_features", "boundary_non_state_dropped", "matched_places_pep", "matched_places_boundary")}),
    "population_drift": obj({"pep_column": S, "n": I, "median_pct": N, "p05_pct": N, "p95_pct": N, "max_abs_pct": N, "n_over_5pct": I, "total_places": I, "total_pep": I, "note": S}),
    "pos_bed_ledger": obj({"rows_in": I, "hospital_rows": I, "active_hospitals": I, "excluded_foreign": I, "excluded_foreign_beds": I, "excluded_territories": I, "excluded_territory_beds": I,
                           "in_scope_hospitals": I, "in_scope_beds": I, "remapped_fips": I, "assigned_to_county_hospitals": I, "assigned_to_county_beds": I,
                           "unassigned_hospitals": I, "unassigned_beds": I, "unassigned_reasons": arr(obj({"reason": S, "hospitals": I, "beds": I})),
                           "null_bed_hospitals": I, "multi_ccn_address_groups": I, "multi_ccn_address_beds": I, "transplant_zero_bed_rows": I}),
    "suppression_ledger": obj({"rows": I, "locations": arr(S), "measures": I, "types": arr(RATE_TYPE), "footnote": S, "population": I}),
    "not_published_ledger": obj({"states": arr(ST), "counties": I, "measures_year_2023": I, "note": S}),
    "national_rollup": arr(obj({"measure_id": MID, "us_row_crude": NN, "us_row_age_adjusted": NN, "county_wmean_crude": NN, "diff_pp": NN, "scope": S, "tolerance_pp": N, "within_tolerance": B})),
    "nhsn_vs_pos": obj({"median_ratio": N, "p05": N, "p95": N, "n_states": I, "note": S}),
})

SCHEMAS["correlations"] = top("correlations", {
    "method": S, "measure_ids": arr(MID, 40), "not_causal": S, "model_inputs_caveat": S,
    "crude": obj({"rho": arr(arr(NN, 40), 40), "n": arr(arr(I, 40), 40)}),
    "age_adjusted": obj({"rho": arr(arr(NN, 40), 40), "n": arr(arr(I, 40), 40)}),
    "top_pairs": arr(obj({"a": MID, "b": MID, "type": RATE_TYPE, "rho": N, "n": I, "direction": {"enum": ["positive", "negative"]}})),
    "s05_floor_n": I, "concordance_rule": S,
    "s05_pairs": obj({t: arr(obj({"role": {"enum": ["strong_positive", "strong_negative", "near_zero"]}, "a": MID, "b": MID, "rho": N, "n": I, "median_a": N, "median_b": N,
                                   "both_above": I, "both_below": I, "above_below": I, "below_above": I, "concordant": I, "discordant": I, "share_concordant": N}), 3) for t in TYPES}),
    "beds": obj({"definition": S, "crude": arr(NN, 40), "age_adjusted": arr(NN, 40), "n_crude": arr(I, 40), "n_age_adjusted": arr(I, 40), "note": S}),
})

CFG = obj({"c": {"type": "integer", "minimum": 1}, "occupancy": N, "los_days": N, "surge": N}, ["c", "occupancy", "los_days", "surge"])
SCHEMAS["capacity_model"] = top("capacity_model", {
    "label": {"const": "SIMULATED"}, "model": {"const": "M/M/c (Erlang-C) with Erlang-B blocking companion"}, "formulas": arr(S, lo=5), "assumptions": arr(S, lo=5),
    "limitations": arr(S, lo=3), "no_individual_advice": S, "defaults": CFG,
    "scale_note": S, "los_note": S,
    "hospital_size_quantiles": obj({"basis": S, "n": I, "p10": N, "p25": N, "p50": N, "p75": N, "p90": N, "max": N}),
    "presets": arr(obj({"id": S, "label": S, "c": I, "basis": S, "tag": TAG}), lo=4),
    "state_baseline_occupancy": obj({"week": DATE, "abbr": arr(ST), "pct_occupied": arr(NN), "note": S}),
    "curves": arr(obj({"c": I, "rho": arr(N), "p_wait": arr(NN), "wq_over_los": arr(NN), "p_block": arr(N), "stable": arr(B)}), lo=4),
})

SCHEMAS["capacity_test_vectors"] = top("capacity_test_vectors", {
    "tolerance_rel": {"type": "number", "exclusiveMinimum": 0}, "tolerance_abs": N, "algorithm": arr(S, lo=4), "parity_keys": arr(S, lo=5),
    "vectors": arr(obj({"id": S, "kind": {"enum": ["closed_form", "reference", "unstable", "large_c", "littles_law"]}, "note": S,
                        "inputs": obj({"c": I, "lambda_per_day": N, "los_days": N}),
                        "expected": obj({"stable": B, "offered_load": N, "rho": N, "p_wait": NN, "wq_days": NN, "ws_days": NN, "lq": NN, "ls": NN, "p_block": N, "blocked_per_day": N})}), lo=25),
})

SCHEMAS["boundaries"] = top("boundaries", {
    "source": S, "vintage": S, "resolution": S, "projection": S, "excluded": S,
    "bbox": arr(N, 4), "feature_count": {"const": NC}, "format": {"const": "geojson-quantized-lonlat"},
    "decimals": I, "fips": PER_COUNTY(FIPS),
    "geometry": obj({"type": {"const": "FeatureCollection"}, "features": arr(obj({"type": {"const": "Feature"}, "properties": obj({"fips": FIPS}), "geometry": obj({"type": {"enum": ["Polygon", "MultiPolygon"]}, "coordinates": {"type": "array"}})}), NC)}),
})

SCHEMAS["facts"] = top("facts", {"facts": {"type": "object", "minProperties": 25, "additionalProperties": tv()},
    "records": {"type": "object", "minProperties": 5, "additionalProperties": obj({"value": {}, "tag": TAG, "note": S}, ["value", "tag", "note"])}})

SCHEMAS["validation"] = top("validation", {
    "checks": arr(obj({"id": S, "description": S, "passed": B, "detail": S}), lo=10), "all_passed": B, "limitations_observed": arr(S, lo=4),
})


B64 = {"type": "string", "pattern": "^[A-Za-z0-9+/]*={0,2}$"}
_lens_t = lambda: obj({"value": B64, "wide_ci": B64, "eb_delta": B64, "eb_shrinkage": B64, "deciles": arr(N, 9), "min": N, "max": N})  # noqa: E731
SCHEMAS["lens"] = top("lens", {
    "measure_id": MID, "year": {"enum": [2022, 2023]}, "n": {"const": NC}, "order": S, "encoding": arr(S, lo=6),
    "crude": _lens_t(), "age_adjusted": _lens_t()})

SCHEMAS["week_strip"] = top("week_strip", {
    "source": S, "weeks": arr(DATE, 104), "abbr": arr(S, lo=52), "pct_occupied_tenths": arr(arr(IN_, 104), lo=52),
    "beds": arr(arr(IN_, 104), lo=52), "breaks": arr(obj({"date": DATE, "label": S, "week_index": IN_, "in_window": B})),
    "default_state": ST, "default_state_basis": S, "note": S})

SCHEMAS["disc_layout"] = top("disc_layout", {
    "binary": {"const": "disc_layout.bin"}, "endianness": {"const": "little"}, "coordinate_scale": {"const": 32767}, "unit": S,
    "cells": {"const": NC}, "order": S, "layouts": obj({k: obj({"vertices": I, "triangles": I}) for k in ("places", "people")}), "state_outline_vertices": I,
    "sections": arr(obj({"name": S, "dtype": {"enum": ["int16", "uint16", "uint8"]}, "offset": I, "count": I, "note": S}), lo=20),
    "seam_classes": obj({"0": S, "1": S, "2": S}), "method": arr(S, lo=4), "weights": obj({"PLACES": S, "PEOPLE": S}),
    "metrics": obj({k: obj({"layout": S, "tolerance_key_cells": N, "n_key_cells": I, "n_floor_cells": I, "max_rel_err_key_cells": N, "p99_rel_err_key_cells": N,
                            "median_rel_err_key_cells": N, "max_rel_err_all_cells": N, "total_misallocation": N, "area_ratio_sum": N,
                            "total_misallocation_vs_pure_adult_share": N, "floor_cells_max_area_ratio_vs_pure_share": N}, [
        "layout", "tolerance_key_cells", "n_key_cells", "n_floor_cells", "max_rel_err_key_cells", "p99_rel_err_key_cells", "median_rel_err_key_cells", "max_rel_err_all_cells", "total_misallocation", "area_ratio_sum"]) for k in ("PLACES", "PEOPLE")}),
    "shape": obj({"places": obj({"iq_max": N, "iq_median": N, "aspect_max": N, "aspect_p99": N}), "people": obj({"iq_max": N, "iq_median": N, "aspect_max": N, "aspect_p99": N, "cells_aspect_over_10": I}),
                  "bubble_guard": obj({"definition": S, "places_cells_above_0.93": I, "people_cells_above_0.93": I})}),
    "outline": obj({"places": obj({"rim_vertices": I, "rim_radius_min": N, "rim_radius_max": N, "outline_area_ratio": N}), "people": obj({"rim_vertices": I, "rim_radius_min": N, "rim_radius_max": N, "outline_area_ratio": N}),
                    "polygon_sides": I, "note": S}),
    "morph": obj({"state_outlines_shared_vertices": B, "county_cells_shared_vertices": B, "note": S}),
    "connectivity": obj({"states_disconnected_places": arr(ST), "states_disconnected_people": arr(ST), "contiguity_slides": I, "counties_moved_from_seed_cell": I, "note": S}),
    "quantisation_repaired_cells": obj({"places": arr(I), "people": arr(I)}),
    "people_build": obj({"state_outline_max_rel_err": N, "fragmented_cells": I}),
    "states": arr(obj({"abbr": ST, "fips": {"type": "string"}, "region": {"enum": [1, 2, 3, 4]}, "cells": I, "label_places": arr(N, 2), "label_people": arr(N, 2),
                       "inscribed_radius_places": N, "inscribed_radius_people": N, "area_share_places": N, "area_share_people": N, "components_places": I, "components_people": I}), NSTATE),
    "regions": obj({"1": S, "2": S, "3": S, "4": S})})


def run() -> None:
    CONTRACTS.mkdir(parents=True, exist_ok=True)
    for name, sc in SCHEMAS.items():
        (CONTRACTS / f"{name}.schema.json").write_text(json.dumps(sc, indent=1, sort_keys=True) + "\n")
    print(f"{len(SCHEMAS)} schemas written")


if __name__ == "__main__":
    run()
