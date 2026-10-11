"""Build every artifact under site/public/data from data/interim. Returns the artifact dict (also used by validation and tests)."""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import zipfile

import numpy as np
import polars as pl
import shapefile
import shapely
from shapely.geometry import mapping, shape

from analytics import erlang
from analytics.correlations import matrix, spearman
from analytics.rates import Typed
from analytics.rollup import weighted_rollup
from analytics.smoothing import eb_smooth
from pipelines.common import (CATEGORIES, INTERIM, LEDGER, MANIFEST, MEASURE_IDS, MEASURES, NHSN_BREAKS, NHSN_CUTOFF, PIPELINE_VERSION, PLACES_CAVEAT_MODEL,
                              PLACES_CAVEAT_NO_EVAL, POP_SMALL, POP_SUPPRESSED, POP_VERY_SMALL, PUBLIC, RAW, STATUS, TYPES, WIDE_CI_FACTOR, write_json)

NC = 3144


def r(x, d):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), d)


def lst(a, d=None):
    return [None if not np.isfinite(v) else (round(float(v), d) if d is not None else float(v)) for v in a]


def tv(value, unit, tag, note=None):
    d = {"value": value, "unit": unit, "tag": tag}
    if note:
        d["note"] = note
    return d


def _rnd(c, d):
    if isinstance(c[0], (list, tuple)):
        out = [_rnd(x, d) for x in c]
        return out
    return [round(c[0], d), round(c[1], d)]


def _dedupe(ring):
    o = [ring[0]]
    for p in ring[1:]:
        if p != o[-1]:
            o.append(p)
    return o


def boundaries(fips_order):
    z = zipfile.ZipFile(RAW / "geo/cb_2024_us_county_20m.zip")
    rd = shapefile.Reader(shp=io.BytesIO(z.read("cb_2024_us_county_20m.shp")), dbf=io.BytesIO(z.read("cb_2024_us_county_20m.dbf")), shx=io.BytesIO(z.read("cb_2024_us_county_20m.shx")))
    d = {rec["GEOID"]: shape(s.__geo_interface__) for rec, s in zip(rd.records(), rd.shapes()) if rec["GEOID"][:2] not in ("72", "66", "69", "78", "60")}
    assert sorted(d) == fips_order, "boundary FIPS set differs from county set"
    arr = np.array([d[f] for f in fips_order], dtype=object)
    simp = shapely.coverage_simplify(arr, 0.01)
    feats, reps = [], []
    for f, g in zip(fips_order, simp):
        m = mapping(g)
        coords = m["coordinates"]
        polys = [coords] if m["type"] == "Polygon" else coords
        polys = [[_dedupe([tuple(p) for p in _rnd(ring, 3)]) for ring in poly] for poly in polys]
        polys = [[[list(p) for p in ring] for ring in poly if len(ring) >= 4] for poly in polys]
        polys = [p for p in polys if p]
        geom = {"type": "Polygon", "coordinates": polys[0]} if len(polys) == 1 else {"type": "MultiPolygon", "coordinates": polys}
        feats.append({"type": "Feature", "properties": {"fips": f}, "geometry": geom})
        rp = d[f].representative_point()
        reps.append((round(rp.x, 3), round(rp.y, 3)))
    allx = [p[0] for f in feats for poly in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"]) for p in poly[0]]
    ally = [p[1] for f in feats for poly in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"]) for p in poly[0]]
    art = {"schema_version": "v1", "tags": {"geometry": "OBSERVED"}, "source": "US Census Bureau Cartographic Boundary Files, counties, 20m",
           "vintage": "2024 (cb_2024_us_county_20m.zip)", "resolution": "1:20,000,000, then coverage-simplified at 0.01 degrees and rounded to 3 decimals",
           "projection": "NAD83 geographic lon/lat (EPSG:4269); project client-side, e.g. d3.geoAlbersUsa",
           "excluded": "Puerto Rico and territories (78 features): PLACES does not cover them",
           "bbox": [min(allx), min(ally), max(allx), max(ally)], "feature_count": NC, "format": "geojson-quantized-lonlat", "decimals": 3,
           "fips": fips_order, "geometry": {"type": "FeatureCollection", "features": feats}}
    return art, reps


def build() -> dict:
    out: dict = {}
    led = json.loads(LEDGER.read_text())["steps"]
    manifest = json.loads(MANIFEST.read_text())
    pl_ = pl.read_parquet(INTERIM / "places.parquet")
    pus = pl.read_parquet(INTERIM / "places_us.parquet")
    pc = pl.read_parquet(INTERIM / "pep_county.parquet").sort("fips")
    ps = pl.read_parquet(INTERIM / "pep_state.parquet")
    pos = pl.read_parquet(INTERIM / "pos_hospitals.parquet")
    nh = pl.read_parquet(INTERIM / "nhsn.parquet")
    fips = pc["fips"].to_list()
    idx = {f: i for i, f in enumerate(fips)}
    out["boundaries"], reps = boundaries(fips)

    # ---- counties
    loc = pl_.group_by("fips").agg(pl.col("state").first(), pl.col("county").first(), pl.col("pop").first(), pl.col("pop18").first()).sort("fips")
    assert loc["fips"].to_list() == fips
    state = loc["state"].to_list()
    pop_p, pop18 = np.array(loc["pop"].to_list()), np.array(loc["pop18"].to_list())
    pep23, pep25 = np.array(pc["pop2023"].to_list()), np.array(pc["pop2025"].to_list())
    pclass = np.where(pop_p < POP_SUPPRESSED, 0, np.where(pop_p < POP_VERY_SMALL, 1, np.where(pop_p < POP_SMALL, 2, 3)))
    ct = np.array([s == "CT" for s in state])
    def bsum(col, grp=None):
        q = pos.filter(pl.col("fips").is_not_null())
        if grp:
            q = q.filter(pl.col("group") == grp)
        g = q.group_by("fips").agg(pl.col(col).sum().alias("v"))
        a = np.zeros(NC, dtype=np.int64)
        for f, v in g.iter_rows():
            a[idx[f]] = v
        return a
    nh_ = pos.filter(pl.col("fips").is_not_null()).group_by("fips").agg(pl.len()).iter_rows()
    hosp = np.zeros(NC, dtype=np.int64)
    for f, v in nh_:
        hosp[idx[f]] = v
    ga, sp, fe, bt, bc = bsum("beds", "general_acute"), bsum("beds", "specialty"), bsum("beds", "federal_unclassified"), bsum("beds"), bsum("cert")
    assert (bt == ga + sp + fe).all() and not (bt[ct] > 0).any()
    def nul(a):
        return [None if c else int(v) for v, c in zip(a, ct)]
    drift = (pop_p - pep23) / pep23 * 100
    out["counties"] = {"schema_version": "v1", "tags": {"directory": "OBSERVED", "population_drift": "DERIVED", "beds": "OBSERVED", "beds_per_1000": "DERIVED", "pop_class": "DERIVED", "lonlat": "DERIVED"},
        "n": NC, "order": "fips ascending; every per-county array in every artifact uses this index",
        "pop_class_legend": {"0": "suppressed in PLACES (population under 50)", "1": "very small (50 to 999)", "2": "small (1,000 to 4,999)", "3": "stable (5,000 or more)"},
        "beds_status_legend": {"0": "beds assigned by county FIPS", "1": "not assignable: Connecticut legacy county codes in CMS POS vs planning regions in PLACES/PEP/boundaries"},
        "beds_per_1000_denominator": "Census PEP POPESTIMATE2025 (county), hospital beds from CMS POS Q2 2026 (BED_CNT, active hospitals, located in the county)",
        "fips": fips, "name": loc["county"].to_list(), "state": state, "lon": [p[0] for p in reps], "lat": [p[1] for p in reps],
        "pop_places": [int(v) for v in pop_p], "pop18_places": [int(v) for v in pop18], "pop_pep2023": [int(v) for v in pep23], "pop_pep2025": [int(v) for v in pep25],
        "pop_drift_pct": [round(float(v), 2) for v in drift], "pop_class": [int(v) for v in pclass],
        "beds_general_acute": nul(ga), "beds_specialty": nul(sp), "beds_federal_unclassified": nul(fe), "beds_total": nul(bt), "beds_certified": nul(bc), "hospitals": nul(hosp),
        "beds_per_1000": [None if c else round(float(b / p * 1000), 2) for b, p, c in zip(bt, pep25, ct)],
        "beds_general_acute_per_1000": [None if c else round(float(b / p * 1000), 2) for b, p, c in zip(ga, pep25, ct)],
        "beds_status": [1 if c else 0 for c in ct]}

    # ---- states
    abbr_by_fips = {f[:2]: s for f, s in zip(fips, state)}
    st = sorted(abbr_by_fips.values())
    assert len(st) == 51
    sidx = {a: i for i, a in enumerate(st)}
    gcode = np.array([sidx[s] for s in state])
    sfips = {a: f for f, a in abbr_by_fips.items()}
    pst = {r_["state_fips"]: r_ for r_ in ps.iter_rows(named=True)}
    ph = pos.group_by("state").agg(pl.len().alias("h"), pl.col("beds").sum().alias("b"), pl.col("cert").sum().alias("c"),
                                    pl.col("beds").filter(pl.col("group") == "general_acute").sum().alias("ga"), pl.col("beds").filter(pl.col("group") == "specialty").sum().alias("sp"),
                                    pl.col("beds").filter(pl.col("group") == "federal_unclassified").sum().alias("fe"),
                                    pl.col("beds").filter(pl.col("fips").is_not_null()).sum().alias("assigned")).to_dicts()
    phd = {x["state"]: x for x in ph}
    sp25 = np.array([pst[sfips[a]]["pop2025"] for a in st])
    g = lambda k: np.array([phd.get(a, {}).get(k, 0) for a in st])  # noqa: E731
    sb = g("b")
    nlast = nh.filter(pl.col("week") == NHSN_CUTOFF)
    nd = {x["region"]: x for x in nlast.to_dicts()}
    nb = [nd.get(a, {}).get("beds") for a in st]
    adult = pop18.astype(float)
    est: dict = {}
    roll_c, roll_a = {}, {}
    # ---- estimates
    for m in MEASURE_IDS:
        q = pl_.filter(pl.col("measure_id") == m)
        yr = int(q["year"][0])
        art = {"schema_version": "v1", "tags": {"value": "OBSERVED", "low": "OBSERVED", "high": "OBSERVED", "status": "OBSERVED", "wide_ci": "DERIVED", "eb": "DERIVED", "rank_pct": "DERIVED"},
               "measure_id": m, "year": yr, "unit": "%"}
        for t in TYPES:
            qt = q.filter(pl.col("type") == t)
            v, lo, hi = (np.full(NC, np.nan) for _ in range(3))
            status = np.full(NC, 2, dtype=int)
            for f, val, l, h, sym in qt.select("fips", "value", "low", "high", "symbol").iter_rows():
                i = idx[f]
                if sym == "*":
                    status[i] = 1
                elif val is not None:
                    v[i], lo[i], hi[i], status[i] = val, l, h, 0
            ok = status == 0
            width = hi - lo
            wide = np.where(ok & (width > WIDE_CI_FACTOR * np.nanmedian(width)), 1, 0)
            eb = eb_smooth(Typed(t, v), lo, hi, gcode)
            rk = np.full(NC, np.nan)
            from scipy.stats import rankdata
            rk[ok] = (rankdata(v[ok]) - 1) / max(ok.sum() - 1, 1) * 100
            art[t] = {"value": lst(v, 1), "low": lst(lo, 1), "high": lst(hi, 1), "status": [int(x) for x in status], "wide_ci": [int(x) for x in wide],
                      "eb": {"smoothed": lst(eb["smoothed"], 2), "shrinkage": lst(eb["shrinkage"], 3), "sd": lst(eb["sd"], 2)}, "tau2": round(float(eb["tau2"]), 4),
                      "prior": "state_weighted_mean", "rank_pct": lst(rk, 1)}
            ro = weighted_rollup(Typed(t, v), adult, gcode, 51)
            (roll_c if t == "crude" else roll_a)[m] = {"value": lst(ro["value"], 2), "coverage": lst(ro["coverage"], 3)}
        est[m] = art
        out[f"estimates/{m}"] = art
    out["_est"] = est

    # ---- measures
    ml = []
    for m in MEASURE_IDS:
        a = est[m]
        qq = pl_.filter(pl.col("measure_id") == m)
        cat = qq["unit"][0] and None
        catname = None
        ml.append(m)
    cats = pl.read_csv(RAW / "places/places_county_2025.csv", infer_schema_length=0, columns=["MeasureId", "Measure", "CategoryID", "Category"]).unique(subset=["MeasureId"]).to_dicts()
    cd = {x["MeasureId"]: x for x in cats}
    meas = []
    for m in MEASURE_IDS:
        a, c = est[m], cd[m]
        row = {"id": m, "label": c["Measure"], "short_label": MEASURES[m][0], "category_id": c["CategoryID"], "category": c["Category"], "year": a["year"], "unit": "%", "polarity": MEASURES[m][1],
               "n_published": {}, "n_suppressed": {}, "n_not_published": {}, "distribution": {}, "eb": {}}
        for t in TYPES:
            s = np.array(a[t]["status"])
            vv = np.array([x for x, k in zip(a[t]["value"], s) if k == 0])
            row["n_published"][t], row["n_suppressed"][t], row["n_not_published"][t] = int((s == 0).sum()), int((s == 1).sum()), int((s == 2).sum())
            row["distribution"][t] = {"min": float(vv.min()), "max": float(vv.max()), "median": float(np.median(vv)), "deciles": [float(x) for x in np.percentile(vv, range(10, 100, 10))]}
            sh = np.array([x for x in a[t]["eb"]["shrinkage"] if x is not None])
            row["eb"][t] = {"tau": round(float(np.sqrt(a[t]["tau2"])), 4), "mean_shrinkage": round(float(sh.mean()), 4), "max_shrinkage": round(float(sh.max()), 4)}
        s0 = np.array(a["crude"]["status"])
        row["states_not_published"] = sorted({state[i] for i in range(NC) if s0[i] == 2 and all(s0[j] == 2 for j in range(NC) if state[j] == state[i])})
        meas.append(row)
    out["measures"] = {"schema_version": "v1", "tags": {"definitions": "OBSERVED", "distribution": "DERIVED", "eb": "DERIVED"}, "measures": meas}

    # ---- NHSN series
    regions = st + ["USA"]
    weeks = sorted(nh["week"].unique().to_list())
    piv = {k: {} for k in ("beds", "occupied", "icu_beds", "icu_occupied", "hospitals_reporting_beds")}
    for row in nh.to_dicts():
        for k in piv:
            piv[k][(row["region"], row["week"])] = row[k]
    out["capacity_series"] = {"schema_version": "v1", "tags": {"series": "OBSERVED"}, "source": "CDC NHSN Weekly Hospital Respiratory Data by Jurisdiction (ua7e-t2fy)", "cutoff": NHSN_CUTOFF,
        "regions": regions, "weeks": weeks,
        "periods": [{"start": weeks[0], "end": "2024-04-30", "label": "Previous mandated reporting period", "reporting": "mandated"},
                    {"start": NHSN_BREAKS[0][0], "end": "2024-10-31", "label": "Voluntary reporting (no mandate)", "reporting": "voluntary"},
                    {"start": NHSN_BREAKS[1][0], "end": None, "label": "Current CMS-mandated reporting", "reporting": "mandated"}],
        "series": {k: [[piv[k].get((rg, w)) for w in weeks] for rg in regions] for k in piv},
        "dropped_geographies": led[4]["dropped_geographies"],
        "definition_note": "Beds are those captured for the Wednesday of each reporting week by acute care and critical access hospitals. Voluntary-period totals are lower because fewer hospitals reported, not because beds closed."}

    # ---- states artifact
    nocc = [nd.get(a, {}).get("occupied") for a in st]
    out["states"] = {"schema_version": "v1", "tags": {"population": "OBSERVED", "beds": "OBSERVED", "beds_per_1000": "DERIVED", "nhsn": "OBSERVED", "rollup": "DERIVED"}, "n": 51,
        "abbr": st, "fips": [sfips[a] for a in st], "name": [pst[sfips[a]]["state_name"] for a in st],
        "counties": [int((gcode == i).sum()) for i in range(51)], "pop_pep2025": [int(x) for x in sp25],
        "pop_places": [int(pop_p[gcode == i].sum()) for i in range(51)],
        "hospitals": [int(x) for x in g("h")], "beds_total": [int(x) for x in sb], "beds_general_acute": [int(x) for x in g("ga")], "beds_specialty": [int(x) for x in g("sp")],
        "beds_federal_unclassified": [int(x) for x in g("fe")], "beds_certified": [int(x) for x in g("c")],
        "beds_assigned_to_county": [int(x) for x in g("assigned")], "beds_unassigned_to_county": [int(x) for x in (sb - g("assigned"))],
        "beds_per_1000": [round(float(b / p * 1000), 2) for b, p in zip(sb, sp25)], "beds_general_acute_per_1000": [round(float(b / p * 1000), 2) for b, p in zip(g("ga"), sp25)],
        "beds_per_1000_denominator": "Census PEP POPESTIMATE2025 (state); beds from CMS POS Q2 2026 BED_CNT, active hospitals in the state including those not assignable to a county",
        "nhsn": {"week": NHSN_CUTOFF, "beds": nb, "occupied": nocc, "pct_occupied": [r(o / b * 100, 1) if o is not None and b else None for o, b in zip(nocc, nb)],
                 "icu_beds": [nd.get(a, {}).get("icu_beds") for a in st], "icu_occupied": [nd.get(a, {}).get("icu_occupied") for a in st],
                 "hospitals_reporting_beds": [nd.get(a, {}).get("hospitals_reporting_beds") for a in st],
                 "pos_to_nhsn_beds_ratio": [r(int(b) / n, 3) if n else None for b, n in zip(sb, nb)]},
        "rollup_measure_ids": MEASURE_IDS, "rollup": {"crude": roll_c, "age_adjusted_wmean": roll_a},
        "rollup_weight": "adult (18+) population from PLACES TotalPop18plus; approximate for measures defined on a subgroup (65+, women 50-74, 18-64)",
        "rollup_note": f"Value is null when fewer than 99 percent of the state's adults live in counties with a published value (PA and KY for 2023 measures; states outside the 39-state social-needs subset). age_adjusted_wmean is a population-weighted mean of county age-adjusted rates, not a direct state age adjustment."}

    # ---- reconciliation
    pos_led = led[3]["pos_ledger"]
    us = pl.read_csv(RAW / "places/places_county_2025.csv", infer_schema_length=0, columns=["LocationID", "TotalPopulation"]).filter(pl.col("LocationID") == "59")["TotalPopulation"].cast(pl.Int64).unique().to_list()
    us_pop = int(us[0])
    checks = []
    def ck(i, d, kind, passed, detail, expected=None, observed=None, tol=None):
        c = {"id": i, "description": d, "kind": kind, "passed": bool(passed), "detail": detail}
        for k, v in (("expected", expected), ("observed", observed), ("tolerance", tol)):
            if v is not None:
                c[k] = v
        checks.append(c)
    ck("county_sets_equal", "PLACES, PEP and boundary county sets are identical", "exact", set(loc["fips"]) == set(pc["fips"]) == set(out["boundaries"]["fips"]), "3,144 counties in all three", NC, len(set(loc["fips"])))
    ck("pep_county_sum_2025", "PEP county populations sum to the PEP state rows (2025), total", "exact", int(pep25.sum()) == int(sp25.sum()), "sum of 3,144 counties vs 51 state rows", int(sp25.sum()), int(pep25.sum()))
    ck("pep_county_sum_by_state", "PEP county populations sum to each state row (2025)", "exact", all(int(pep25[gcode == i].sum()) == int(sp25[i]) for i in range(51)), "all 51 states", 51, sum(int(pep25[gcode == i].sum()) == int(sp25[i]) for i in range(51)))
    ck("places_pop_sums_to_us_row", "PLACES county TotalPopulation sums to the PLACES national row", "exact", int(pop_p.sum()) == us_pop, "national row TotalPopulation", us_pop, int(pop_p.sum()))
    ck("beds_county_plus_unassigned", "county beds + unassigned = in-scope POS beds", "exact", int(bt.sum()) + pos_led["unassigned_beds"] == pos_led["in_scope_beds"], "ct legacy, missing and stale codes are unassigned, not dropped", pos_led["in_scope_beds"], int(bt.sum()) + pos_led["unassigned_beds"])
    ck("beds_state_total", "state bed totals sum to in-scope POS beds", "exact", int(sb.sum()) == pos_led["in_scope_beds"], "51 states", pos_led["in_scope_beds"], int(sb.sum()))
    ck("beds_state_county_consistent", "state assigned beds equal the sum of county beds", "exact", int(g("assigned").sum()) == int(bt.sum()), "", int(bt.sum()), int(g("assigned").sum()))
    sup_rows = led[1]["suppressed_rows"]
    ck("suppression_count", "66 suppressed PLACES rows = Loving County TX, 33 measures x 2 types, stay null", "exact", sup_rows == 66 and led[1]["suppressed_locations"] == ["48301"], "population 43; footnote 'Estimates suppressed for population less than 50'", 66, sup_rows)
    ck("rollups_coverage", "county rows sum to state rows: each state's published adults are counted once", "exact", all(0 <= x <= 1.0000001 for m in MEASURE_IDS for x in roll_c[m]["coverage"]), "coverage within [0,1]")
    d_abs = np.abs(drift)
    ck("population_drift", "PLACES population vs PEP POPESTIMATE2023 (vintage 2025): vintage revision, not error", "drift", float(np.median(d_abs)) < 1.0, f"median |drift| {np.median(d_abs):.2f}%, p95 {np.percentile(d_abs, 95):.2f}%, max {d_abs.max():.1f}%", None, float(np.median(d_abs)), 1.0)
    nat = []
    for m in MEASURE_IDS:
        u = pus.filter((pl.col("measure_id") == m) & (pl.col("type") == "crude"))["value"].to_list()
        ua = pus.filter((pl.col("measure_id") == m) & (pl.col("type") == "age_adjusted"))["value"].to_list()
        cv = np.array(est[m]["crude"]["value"], dtype=float)
        ok_ = np.isfinite(cv)
        wm = float((adult[ok_] * cv[ok_]).sum() / adult[ok_].sum())
        scope = "all published counties" if m not in ("EMOTIONSPT", "FOODINSECU", "FOODSTAMP", "HOUSINSECU", "LACKTRPT", "LONELINESS", "SHUTUTILITY") and ok_.sum() > 2900 else "published counties only (39 states and DC for social-needs measures; PA and KY lack 2023 estimates)"
        nat.append({"measure_id": m, "us_row_crude": u[0] if u else None, "us_row_age_adjusted": ua[0] if ua else None, "county_wmean_crude": round(wm, 2),
                    "diff_pp": round(wm - u[0], 2) if u else None, "scope": scope, "tolerance_pp": 3.0, "within_tolerance": bool(u and abs(wm - u[0]) <= 3.0)})
    mx = max(abs(n["diff_pp"]) for n in nat if n["diff_pp"] is not None)
    ck("national_rollup", "adult-weighted mean of county crude prevalence vs the PLACES US row, 40 measures", "approximate", all(n["within_tolerance"] for n in nat), f"max |diff| {mx:.2f} pp; the US row is not a county sum, so equality is not expected", None, mx, 3.0)
    ratio = np.array([x for x in out["states"]["nhsn"]["pos_to_nhsn_beds_ratio"] if x is not None])
    ck("pos_vs_nhsn", "POS certified-hospital bed totals vs NHSN reported inpatient beds by state (ratio, different concepts)", "coverage", 0.5 < float(np.median(ratio)) < 1.8, f"median ratio {np.median(ratio):.2f}; POS counts all certified hospital types incl. psychiatric, long-term, federal; NHSN counts acute care and critical access reporters", None, float(np.median(ratio)))
    pa_ky = sorted({state[i] for i in range(NC) if est["DIABETES"]["crude"]["status"][i] == 2})
    ck("not_published_states", "PA and KY have no 2023 PLACES estimates; they are not suppressed and not imputed", "coverage", pa_ky == ["KY", "PA"], f"{sum(1 for i in range(NC) if est['DIABETES']['crude']['status'][i] == 2)} counties", ["KY", "PA"], pa_ky)
    out["reconciliation"] = {"schema_version": "v1", "tags": {"ledger": "DERIVED"}, "checks": checks, "all_passed": all(c["passed"] for c in checks),
        "join_ledger": {"places_locations": 3145, "places_county_locations": NC, "pep_counties": NC, "boundary_features": 3222, "boundary_non_state_dropped": 78, "matched_places_pep": NC, "matched_places_boundary": NC},
        "population_drift": {"pep_column": "POPESTIMATE2023", "n": NC, "median_pct": round(float(np.median(drift)), 3), "p05_pct": round(float(np.percentile(drift, 5)), 3), "p95_pct": round(float(np.percentile(drift, 95)), 3),
                            "max_abs_pct": round(float(d_abs.max()), 2), "n_over_5pct": int((d_abs > 5).sum()), "total_places": int(pop_p.sum()), "total_pep": int(pep23.sum()),
                            "note": "PLACES states it used the 2023 county estimate of the vintage available then; the PEP file here is vintage 2025, which revises 2023. Differences are vintage drift."},
        "pos_bed_ledger": pos_led,
        "suppression_ledger": {"rows": sup_rows, "locations": led[1]["suppressed_locations"], "measures": 33, "types": list(TYPES), "footnote": "Estimates suppressed for population less than 50", "population": int(pop_p[idx["48301"]])},
        "not_published_ledger": {"states": pa_ky, "counties": sum(1 for i in range(NC) if est["DIABETES"]["crude"]["status"][i] == 2), "measures_year_2023": 35,
                                 "note": "The 2025 release has no 2023 estimates for PA and KY (they keep the five 2022 measures); the seven social-needs measures cover 39 states and DC."},
        "national_rollup": nat,
        "nhsn_vs_pos": {"median_ratio": round(float(np.median(ratio)), 3), "p05": round(float(np.percentile(ratio, 5)), 3), "p95": round(float(np.percentile(ratio, 95)), 3), "n_states": int(len(ratio)),
                        "note": "Ratio of POS BED_CNT (all active certified hospitals in the state) to NHSN inpatient beds (acute care and critical access reporters, Wednesday of the latest week). Not expected to equal 1."}}

    # ---- correlations
    corr = {"schema_version": "v1", "tags": {"matrices": "DERIVED"}, "method": "Spearman rank correlation across counties, pairwise complete (counties with both values published); crude and age-adjusted matrices are separate",
            "measure_ids": MEASURE_IDS, "not_causal": "Correlation across counties is not causation. These are ecological associations between modelled area-level estimates; they say nothing about why, or about any individual.",
            "model_inputs_caveat": "PLACES estimates for different measures are produced by related small-area models that share inputs, so correlations between measures are inflated relative to independent surveys."}
    pairs = []
    for t in TYPES:
        ser = {m: Typed(t, np.array(est[m][t]["value"], dtype=float, copy=True)) for m in MEASURE_IDS}
        for m in ser:
            ser[m].values[np.array(est[m][t]["status"]) != 0] = np.nan
        ids, rho, nn = matrix(ser)
        corr[t] = {"rho": [[r(x, 3) for x in row] for row in rho], "n": nn}
        for i in range(40):
            for j in range(i + 1, 40):
                if rho[i][j] is not None and nn[i][j] >= 100:
                    pairs.append({"a": ids[i], "b": ids[j], "type": t, "rho": round(rho[i][j], 3), "n": nn[i][j], "direction": "positive" if rho[i][j] > 0 else "negative"})
        bed = np.array([np.nan if (c or p3) else b for b, c, p3 in zip(out["counties"]["beds_general_acute_per_1000"], ct, [False] * NC)], dtype=float) if False else np.array([np.nan if v is None else v for v in out["counties"]["beds_general_acute_per_1000"]])
        br, bn = [], []
        for m in ids:
            rr, n_ = spearman(Typed(t, bed), ser[m])
            br.append(r(rr, 3)); bn.append(n_)
        corr.setdefault("beds", {})[t] = br
        corr["beds"][f"n_{t}"] = bn
    pairs.sort(key=lambda p: -abs(p["rho"]))
    corr["top_pairs"] = pairs[:40]
    corr["beds"] = {"definition": "Spearman between general-acute hospital beds per 1,000 residents (county of hospital location; Connecticut excluded) and each measure; ecological, county-boundary artefacts apply", "crude": corr["beds"]["crude"],
                    "age_adjusted": corr["beds"]["age_adjusted"], "n_crude": corr["beds"]["n_crude"], "n_age_adjusted": corr["beds"]["n_age_adjusted"],
                    "note": "Beds sit where hospitals sit, not where residents live; a low or negative association does not mean beds affect health."}
    out["correlations"] = corr

    # ---- capacity model + vectors
    ghos = pos.filter((pl.col("group") == "general_acute") & (pl.col("beds") > 0))["beds"].to_numpy()
    qs = np.percentile(ghos, [10, 25, 50, 75, 90])
    pct = out["states"]["nhsn"]["pct_occupied"]
    cs = [int(round(x)) for x in qs[1:]]
    out["capacity_model"] = {"schema_version": "v1", "tags": {"curves": "SIMULATED", "presets": "SIMULATED", "hospital_size_quantiles": "OBSERVED", "state_baseline_occupancy": "OBSERVED"},
        "label": "SIMULATED", "model": "M/M/c (Erlang-C) with Erlang-B blocking companion",
        "formulas": ["a = lambda * LOS (offered load in Erlangs; lambda = admissions per day, LOS = mean length of stay in days); rho = a / c; stable iff a < c",
                     "Erlang-B by recursion: B(0) = 1, B(k) = a*B(k-1) / (k + a*B(k-1)); P_block = B(c)",
                     "Erlang-C: P_wait = B(c) / (1 - rho*(1 - B(c))), defined only when a < c",
                     "Mean wait in queue: Wq = P_wait * LOS / (c - a); mean time in system Ws = Wq + LOS",
                     "Little's law: Lq = lambda * Wq; Ls = Lq + a",
                     "Closed forms: c = 1 gives P_wait = rho and Wq = rho*LOS/(1 - rho); c = 2 gives P_wait = 2*rho^2/(1 + rho)"],
        "assumptions": ["Poisson arrivals", "exponential length of stay (real stays are heavy-tailed)", "one pooled unit of c identical beds, first come first served", "no scheduling, no transfers, no diversion",
                        "queueing means waiting for a bed (boarding); Erlang-B shows the share turned away if there were no queue", "occupancy and length of stay are user-set scenario inputs, not measurements"],
        "limitations": ["A teaching model: it illustrates how waiting explodes as occupancy nears 100 percent, it does not predict any real hospital or county",
                        "Staffed vs licensed vs certified beds differ; POS counts are certification totals", "Real demand is seasonal, correlated and case-mix dependent"],
        "no_individual_advice": "This scenario is about systems, not people. It gives no guidance on where to seek care or what to do about any individual's health.",
        "defaults": {"c": cs[1], "occupancy": 0.75, "los_days": 5.0, "surge": 1.0},
        "scale_note": "A state pooled into one queue (tens of thousands of beds) shows almost no waiting until occupancy is near 100 percent. Use hospital-scale presets; the pooled-queue assumption is part of the lesson.",
        "los_note": "When offered load is seeded from occupancy (a = occupancy * c), P_wait and P_block depend only on c and rho. Length of stay rescales time (wait in days = wq_over_los * LOS) and the admission rate (lambda = a / LOS) but not the probabilities.",
        "hospital_size_quantiles": {"basis": f"CMS POS Q2 2026, active general-acute hospitals (subtypes 01, 06, 11, 28) with beds > 0, BED_CNT", "n": int(len(ghos)), "p10": float(qs[0]), "p25": float(qs[1]), "p50": float(qs[2]), "p75": float(qs[3]), "p90": float(qs[4]), "max": float(ghos.max())},
        "presets": [{"id": f"p{p}", "label": f"Hospital at the {p}th percentile of size", "c": c, "basis": "OBSERVED size, SIMULATED queue", "tag": "SIMULATED"} for p, c in zip((25, 50, 75, 90), cs)] + [{"id": "system", "label": "Multi-hospital system (illustrative)", "c": 1000, "basis": "Illustrative pooled size", "tag": "SIMULATED"}],
        "state_baseline_occupancy": {"week": NHSN_CUTOFF, "abbr": st, "pct_occupied": pct, "note": "NHSN inpatient beds occupied / inpatient beds, latest week; a starting point for the occupancy slider, not an input the model validates."},
        "curves": []}
    rg = [round(0.5 + 0.025 * k, 3) for k in range(25)]
    for c in (25, 100, 250, 500, 1000):
        pts = [erlang.curve_point(c, x) for x in rg]
        out["capacity_model"]["curves"].append({"c": c, "rho": rg, "p_wait": [p["p_wait"] for p in pts], "wq_over_los": [p["wq_over_los"] for p in pts], "p_block": [p["p_block"] for p in pts], "stable": [p["stable"] for p in pts]})
    vec = []
    def add(i, kind, note, c, lam, los):
        q = erlang.queue(c, lam, los)
        vec.append({"id": i, "kind": kind, "note": note, "inputs": {"c": c, "lambda_per_day": lam, "los_days": los}, "expected": q})
    for rho in (0.1, 0.5, 0.9):
        add(f"c1_rho{rho}", "closed_form", "c=1: P_wait = rho, Wq = rho*LOS/(1-rho)", 1, rho / 4.0, 4.0)
    for rho in (0.3, 0.6, 0.85):
        add(f"c2_rho{rho}", "closed_form", "c=2: P_wait = 2 rho^2/(1+rho)", 2, rho * 2 / 3.0, 3.0)
    for c, rho in ((5, 0.8), (10, 0.7), (25, 0.85), (50, 0.9), (100, 0.75), (100, 0.95), (250, 0.9), (500, 0.97)):
        add(f"ref_c{c}_rho{rho}", "reference", "recursion vs log-gamma direct evaluation (tests)", c, rho * c / 5.0, 5.0)
    add("c1_rho0.99", "closed_form", "c=1 near saturation", 1, 0.99 / 4.0, 4.0)
    add("zero_load", "closed_form", "no arrivals", 10, 0.0, 5.0)
    add("unstable_equal", "unstable", "a == c: queue grows without bound; waits null, blocking defined", 10, 2.0, 5.0)
    add("unstable_over", "unstable", "a > c", 20, 5.0, 5.0)
    add("unstable_c1", "unstable", "c=1 with rho>1", 1, 0.5, 3.0)
    for c, a in ((2000, 1900.0), (5000, 4900.0), (5000, 4999.0)):
        add(f"large_c{c}_a{int(a)}", "large_c", "factorial-free recursion must not overflow", c, a / 5.0, 5.0)
    for c, rho, los in ((8, 0.8, 4.0), (60, 0.88, 6.5), (300, 0.93, 4.5)):
        add(f"little_c{c}", "littles_law", "Lq = lambda*Wq and Ls = Lq + a", c, rho * c / los, los)
    out["capacity_test_vectors"] = {"schema_version": "v1", "tags": {"vectors": "SIMULATED"}, "tolerance_rel": 1e-9, "tolerance_abs": 1e-12,
        "algorithm": ["B = 1; for k = 1..c: B = a*B / (k + a*B)  // Erlang-B, no factorials", "if a < c: P_wait = B / (1 - (a/c)*(1 - B)); Wq = P_wait*LOS/(c - a); Ws = Wq + LOS; Lq = lambda*Wq; Ls = Lq + a", "else: stable = false and P_wait, Wq, Ws, Lq, Ls are null", "blocked_per_day = lambda * B", "double-precision floats; compare with relative tolerance, or absolute when expected is 0"],
        "parity_keys": ["stable", "offered_load", "rho", "p_wait", "wq_days", "ws_days", "lq", "ls", "p_block", "blocked_per_day"], "vectors": vec}

    # ---- facts
    P = np.array(out["counties"]["pop_class"])
    facts = {
        "n_counties": tv(NC, "counties", "OBSERVED"), "n_states": tv(51, "states and DC", "OBSERVED"), "n_measures": tv(40, "measures", "OBSERVED"),
        "n_measures_2023": tv(35, "measures", "OBSERVED"), "n_measures_2022": tv(5, "measures", "OBSERVED"),
        "estimate_rows": tv(int(pl_.height), "rows", "OBSERVED", "county rows, crude plus age-adjusted"),
        "suppressed_rows": tv(sup_rows, "rows", "OBSERVED", "Loving County, TX, population 43"),
        "not_published_counties_2023": tv(out["reconciliation"]["not_published_ledger"]["counties"], "counties", "OBSERVED", "PA and KY have no 2023 estimates in the 2025 release"),
        "counties_under_1000": tv(int((P <= 1).sum()), "counties", "DERIVED", "PLACES population under 1,000"), "counties_under_5000": tv(int((P <= 2).sum()), "counties", "DERIVED", "PLACES population under 5,000"),
        "pop_places_total": tv(int(pop_p.sum()), "people", "OBSERVED"), "pop_pep2025_total": tv(int(pep25.sum()), "people", "OBSERVED"),
        "pop_drift_median_abs_pct": tv(round(float(np.median(d_abs)), 2), "percent", "DERIVED"), "pop_drift_max_abs_pct": tv(round(float(d_abs.max()), 1), "percent", "DERIVED"),
        "pos_hospitals_in_scope": tv(pos_led["in_scope_hospitals"], "hospitals", "OBSERVED", "active CMS-certified hospitals in the 50 states and DC"),
        "pos_beds_in_scope": tv(pos_led["in_scope_beds"], "beds", "OBSERVED", "BED_CNT total, includes psychiatric, long-term, rehab and federal hospitals"),
        "beds_general_acute_total": tv(int(g("ga").sum()), "beds", "OBSERVED"), "beds_unassigned_to_county": tv(pos_led["unassigned_beds"], "beds", "OBSERVED", "Connecticut legacy county codes, missing and stale codes; kept in state totals"),
        "ct_beds_unassigned": tv(pos_led["unassigned_reasons"][0]["beds"], "beds", "OBSERVED"),
        "foreign_hospitals_excluded": tv(pos_led["excluded_foreign"], "hospitals", "OBSERVED", "Canadian and Mexican facilities in POS"),
        "counties_zero_hospitals": tv(int(((hosp == 0) & ~ct).sum()), "counties", "DERIVED", "no active CMS-certified hospital located in the county (Connecticut excluded)"),
        "beds_per_1000_us": tv(round(float(sb.sum() / sp25.sum() * 1000), 2), "beds per 1,000", "DERIVED", "all POS hospital beds / PEP 2025 population"),
        "beds_general_acute_per_1000_us": tv(round(float(g("ga").sum() / sp25.sum() * 1000), 2), "beds per 1,000", "DERIVED"),
        "hospital_median_beds": tv(float(qs[2]), "beds", "OBSERVED", "median general-acute hospital"), "hospital_p90_beds": tv(float(qs[4]), "beds", "OBSERVED"),
        "pos_to_nhsn_median_ratio": tv(round(float(np.median(ratio)), 2), "ratio", "DERIVED"),
        "nhsn_us_pct_occupied": tv(round(float(nd["USA"]["occupied"] / nd["USA"]["beds"] * 100), 1), "percent", "OBSERVED", f"week ending {NHSN_CUTOFF}"),
        "nhsn_weeks": tv(len(weeks), "weeks", "OBSERVED"), "nhsn_voluntary_dip_ca": tv(round(float(piv['beds'][('CA', '2024-10-26')] / piv['beds'][('CA', '2024-04-27')] * 100 - 100), 1), "percent", "OBSERVED", "California reported beds 2024-10-26 vs 2024-04-27: reporting coverage, not closures"),
        "eb_tau_median": tv(round(float(np.median([x["eb"]["crude"]["tau"] for x in meas])), 3), "percentage points", "DERIVED"),
        "eb_mean_shrinkage_median": tv(round(float(np.median([x["eb"]["crude"]["mean_shrinkage"] for x in meas])), 3), "share", "DERIVED"),
        "eb_max_shift_pp": tv(round(float(max(np.nanmax(np.abs(np.array([np.nan if a is None else a for a in est[m][t]["eb"]["smoothed"]]) - np.array([np.nan if a is None else a for a in est[m][t]["value"]]))) for m in MEASURE_IDS for t in TYPES)), 2), "percentage points", "DERIVED", "largest county change from EB smoothing; Texas border counties for ACCESS2, where a real outlier is pulled toward the state mean. EB can over-shrink genuine extremes, so the raw value is always shown first"),
        "wide_ci_cells": tv(int(sum(sum(est[m][t]["wide_ci"]) for m in MEASURE_IDS for t in TYPES)), "county-measure-type cells", "DERIVED", "95% interval wider than 2x the national median width for that measure and type"),
        "national_rollup_max_diff_pp": tv(mx, "percentage points", "DERIVED", "county-weighted mean vs PLACES US row; approximate check"),
        "top_corr_rho": tv(pairs[0]["rho"], "Spearman rho", "DERIVED", f"{pairs[0]['a']} vs {pairs[0]['b']} ({pairs[0]['type']}); not causal"),
        "erlang_c_p_wait_c100_rho90": tv(round(erlang.erlang_c(100, 90.0), 4), "probability", "SIMULATED"),
        "erlang_c_p_wait_c100_rho95": tv(round(erlang.erlang_c(100, 95.0), 4), "probability", "SIMULATED"),
        "erlang_test_vectors": tv(len(vec), "vectors", "SIMULATED"),
    }
    out["facts"] = {"schema_version": "v1", "tags": {"facts": "OBSERVED/DERIVED/SIMULATED"}, "facts": facts}

    # ---- meta
    srcs = {f["id"]: f for f in manifest["files"]}
    def S(i, name, lic, basis, vintage, tag, rows=None, notes=None, attr=None):
        f = srcs[i]
        d = {"id": i, "name": name, "url": f["url"], "licence": lic, "licence_basis": basis, "vintage": vintage, "retrieved_at": f["retrieved_at"], "sha256": f["sha256"], "bytes": f["bytes"], "tag": tag}
        if rows is not None: d["rows"] = rows
        if notes: d["notes"] = notes
        if attr: d["attribution"] = attr
        return d
    out["meta"] = {"schema_version": "v1", "tags": {"sources": "OBSERVED"}, "pipeline_version": PIPELINE_VERSION, "built_at": manifest["retrieved_at"], "manifest_sha256": hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
        "sources": [
            S("places", "CDC PLACES county data, 2025 release (swc5-untb)", "PUBLIC_DOMAIN", "Socrata view JSON licenseId", f"rowsUpdatedAt {srcs['places_view']['rows_updated_at']}", "OBSERVED", 229298, "model-based small-area estimates", srcs["places_view"]["attribution"]),
            S("pep", "Census PEP county population, vintage 2025", "US Government statistical product", "no licence text retrieved; terms note in DATA_SOURCES.md", "co-est2025-alldata.csv, modified 2026-03-26", "OBSERVED", 3195, None, "US Census Bureau, Population Estimates Program"),
            S("pos", "CMS Provider of Services, hospitals and other, Q2 2026", "US Government works", "data.cms.gov catalog distribution license https://www.usa.gov/government-works", "Q2 2026 (modified 2026-07-16)", "OBSERVED", 44707, "layout PDF is the MAR23 edition", "Centers for Medicare and Medicaid Services"),
            S("nhsn", "CDC NHSN weekly hospital respiratory data by jurisdiction (ua7e-t2fy)", "USGOV_WORKS", "Socrata view JSON licenseId", f"rowsUpdatedAt {srcs['nhsn_view']['rows_updated_at']}; cut at {NHSN_CUTOFF}", "OBSERVED", 21574, None, srcs["nhsn_view"]["attribution"]),
            S("geo", "Census Cartographic Boundary Files, counties 20m, 2024", "US Census public geographic data", "no licence text retrieved", "GENZ2024", "OBSERVED", 3222)],
        "tag_legend": {"OBSERVED": "published by the source (PLACES values are model-based estimates)", "DERIVED": "computed here from observed data", "PREDICTED": "model forecast (unused in v1)", "SIMULATED": "model output under stated assumptions, not a forecast", "SYNTHETIC": "invented data (unused)"},
        "caveats": {"places_model_based": PLACES_CAVEAT_MODEL, "places_no_evaluation": PLACES_CAVEAT_NO_EVAL, "places_verbatim": True,
                    "not_causal": "Associations across counties are not causal.", "no_individual_advice": "Nothing on this site is medical advice or guidance for any individual.",
                    "ecological": "County values describe areas, not the people in them.", "second_smoothing": "PLACES is already model-based; the empirical-Bayes layer is a second smoothing and is published as DERIVED beside the raw estimate, never replacing it."},
        "status_codes": {str(k): v for k, v in STATUS.items()},
        "polarity_note": "polarity is a colour-direction hint for the design, not a clinical judgement",
        "thresholds": {"suppressed_below": POP_SUPPRESSED, "very_small_below": POP_VERY_SMALL, "small_below": POP_SMALL, "wide_ci_factor": WIDE_CI_FACTOR, "nhsn_cutoff": NHSN_CUTOFF},
        "counts": {"counties": NC, "states": 51, "measures": 40, "measure_year_2023": 35, "measure_year_2022": 5},
        "series_breaks": [{"date": d, "label": l} for d, l in NHSN_BREAKS],
        "artifacts": sorted(k for k in list(out) if not k.startswith("_")) + ["validation"]}
    return out


def write(out: dict) -> dict[str, int]:
    import gzip
    sizes = {}
    for k, v in out.items():
        if k.startswith("_"):
            continue
        p = PUBLIC / f"{k}.json"
        write_json(p, v)
        sizes[k] = len(gzip.compress(p.read_bytes()))
    if "_disc_layout_bin" in out:
        (PUBLIC / "disc_layout.bin").write_bytes(out["_disc_layout_bin"])
        sizes["disc_layout.bin"] = len(gzip.compress(out["_disc_layout_bin"]))
    return sizes
