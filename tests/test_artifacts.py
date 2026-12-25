"""Published-artifact tests: schema, suppression, reconciliation, rollups, geometry, honesty."""
import gzip
import json

import numpy as np
import pytest
from jsonschema import Draft202012Validator

from pipelines.common import CONTRACTS, MEASURE_IDS, PLACES_CAVEAT_NO_EVAL, PUBLIC, RAW, TYPES

pytestmark = pytest.mark.slow


def est(m):
    return json.loads((PUBLIC / "estimates" / f"{m}.json").read_text())


def test_all_artifacts_validate():
    from pipelines import validate_artifacts
    assert validate_artifacts.run() == []


def test_sizes_under_400kb_gz():
    for p in PUBLIC.rglob("*.json"):
        assert len(gzip.compress(p.read_bytes())) < 400_000, p.name


def test_no_banned_dashes_anywhere():
    root = PUBLIC.parents[2]
    for p in list(PUBLIC.rglob("*.json")) + list((root / "docs").glob("*.md")) + list((root / "data" / "contracts").glob("*.json")) + list((root / "pipelines").rglob("*.py")) + list((root / "analytics").glob("*.py")) + list((root / "tests").glob("*.py")):
        t = p.read_text()
        assert chr(0x2014) not in t and chr(0x2015) not in t, p


def test_suppression_never_imputed(art):
    i = art("counties")["fips"].index("48301")
    for m in MEASURE_IDS:
        for t in TYPES:
            e = est(m)[t]
            if e["status"][i] == 1:
                assert e["value"][i] is None and e["low"][i] is None and e["eb"]["smoothed"][i] is None and e["rank_pct"][i] is None


def test_status_semantics(art):
    e = est("DIABETES")["crude"]
    st = np.array(e["status"]); v = np.array([x is None for x in e["value"]])
    assert ((st != 0) == v).all()
    st_c = np.array(art("counties")["state"])
    assert set(st_c[st == 2]) == {"PA", "KY"} and (st == 2).sum() == 187
    assert (np.array(est("DENTAL")["crude"]["status"]) == 2).sum() == 0     # 2022 measure: PA and KY present
    assert (np.array(est("LONELINESS")["crude"]["status"]) == 2).sum() > 187


def test_raw_values_match(art):
    if not (RAW / "places/places_county_2025.csv").exists():
        pytest.skip("data/raw is gitignored; fetch it with the pipeline to run this test")
    import polars as pl
    raw = pl.read_csv(RAW / "places/places_county_2025.csv", infer_schema_length=0).filter(pl.col("LocationID") != "59").sample(n=300, seed=1)
    idx = {f: i for i, f in enumerate(art("counties")["fips"])}
    for r in raw.iter_rows(named=True):
        t = "crude" if r["Data_Value_Type"].startswith("Crude") else "age_adjusted"
        pub = est(r["MeasureId"])[t]["value"][idx[r["LocationID"]]]
        assert (pub is None) == (r["Data_Value"] is None)
        if pub is not None:
            assert pub == float(r["Data_Value"])


def test_eb_never_replaces_raw(art):
    e = est("OBESITY")["crude"]
    assert any(abs(s - v) > 0.01 for s, v in zip(e["eb"]["smoothed"], e["value"]) if v is not None)
    assert all((s is None) == (v is None) for s, v in zip(e["eb"]["smoothed"], e["value"]))
    assert all(0 <= s <= 1 for s in e["eb"]["shrinkage"] if s is not None)


def test_reconciliation_all_pass(art):
    r = art("reconciliation")
    assert r["all_passed"], [c["id"] for c in r["checks"] if not c["passed"]]
    assert {c["kind"] for c in r["checks"]} >= {"exact", "approximate", "drift", "coverage"}
    led = r["pos_bed_ledger"]
    assert led["assigned_to_county_beds"] + led["unassigned_beds"] == led["in_scope_beds"]


def test_county_state_bed_rollup(art):
    c, s = art("counties"), art("states")
    for a_, ab in enumerate(s["abbr"]):
        tot = sum(b or 0 for b, st in zip(c["beds_total"], c["state"]) if st == ab)
        assert tot == s["beds_assigned_to_county"][a_]
        assert s["beds_assigned_to_county"][a_] + s["beds_unassigned_to_county"][a_] == s["beds_total"][a_]
    assert all(b is None for b, st in zip(c["beds_total"], c["state"]) if st == "CT")
    assert sum(s["pop_pep2025"]) == sum(c["pop_pep2025"])


def test_rollups_match_recomputation(art):
    c, s, e = art("counties"), art("states"), est("DIABETES")["crude"]
    w = np.array(c["pop18_places"], float); y = np.array([np.nan if v is None else v for v in e["value"]])
    ab = s["abbr"].index("TX")
    m = np.array(c["state"]) == "TX"
    ok = m & np.isfinite(y)
    assert abs((w[ok] * y[ok]).sum() / w[ok].sum() - s["rollup"]["crude"]["DIABETES"]["value"][ab]) < 0.006
    assert s["rollup"]["crude"]["DIABETES"]["value"][s["abbr"].index("PA")] is None
    assert s["rollup"]["crude"]["DIABETES"]["coverage"][s["abbr"].index("PA")] == 0


def test_correlations_typed_symmetric_with_n(art):
    c = art("correlations")
    for t in TYPES:
        r = np.array([[np.nan if x is None else x for x in row] for row in c[t]["rho"]])
        assert np.allclose(r, r.T, equal_nan=True) and np.allclose(np.diag(r), 1.0)
        assert min(min(row) for row in c[t]["n"]) > 0
    assert all(p["type"] in TYPES for p in c["top_pairs"]) and "not causal" in c["not_causal"].lower() or "not causation" in c["not_causal"].lower()


def test_caveats_verbatim_and_tags(art):
    m = art("meta")
    assert m["caveats"]["places_no_evaluation"] == PLACES_CAVEAT_NO_EVAL and m["caveats"]["places_model_based"] == "This dataset contains model-based county estimates."
    assert art("capacity_model")["label"] == "SIMULATED" and art("capacity_model")["tags"]["curves"] == "SIMULATED"
    assert "no individual" in art("capacity_model")["no_individual_advice"].lower() or "not people" in art("capacity_model")["no_individual_advice"].lower()
    assert all(s["sha256"] and s["licence"] for s in m["sources"])
    assert not any("County Health Rankings" in s["name"] for s in m["sources"])


def test_geometry_aligned(art):
    b, c = art("boundaries"), art("counties")
    assert b["fips"] == c["fips"] and [f["properties"]["fips"] for f in b["geometry"]["features"]] == c["fips"]
    assert -180 < b["bbox"][0] < -60 and b["bbox"][2] <= 180  # Aleutian counties cross the antimeridian (max lon ~179.8)
    assert all(-180 < x <= 180 and 15 < y < 72 for x, y in zip(c["lon"], c["lat"]))


def test_nhsn_series_breaks(art):
    s = art("capacity_series")
    assert s["cutoff"] == s["weeks"][-1] and [p["reporting"] for p in s["periods"]] == ["mandated", "voluntary", "mandated"]
    ca = s["series"]["beds"][s["regions"].index("CA")]
    assert ca[s["weeks"].index("2024-10-26")] < 0.7 * ca[s["weeks"].index("2024-04-27")]


def test_deterministic_rebuild():
    from pipelines.common import INTERIM
    if not (INTERIM / "places.parquet").exists():
        pytest.skip("data/interim is gitignored; build it with the pipeline to run this test")
    from pipelines import extras, publish
    out = publish.build()
    extras.apply(out)
    for k in ("counties", "states", "reconciliation", "capacity_test_vectors"):
        assert json.dumps(out[k], sort_keys=True) == json.dumps(json.loads((PUBLIC / f"{k}.json").read_text()), sort_keys=True)
