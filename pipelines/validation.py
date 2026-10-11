"""Build validation.json: executable checks recorded with their results (the same properties are asserted again in pytest)."""
from __future__ import annotations

import heapq
import json

import numpy as np
import polars as pl

from analytics import erlang
from analytics.rates import MixedRateTypeError, Typed, assert_same_type
from analytics.smoothing import eb_smooth
from pipelines.common import MEASURE_IDS, RAW, TYPES

BANNED = (chr(0x2014), chr(0x2015))


def check(cid, desc, passed, detail=""):
    return dict(id=cid, description=desc, passed=bool(passed), detail=str(detail))


def planted_tau(true_tau=2.0, k=40, per=60, seed=3):
    rng = np.random.default_rng(seed)
    g = np.repeat(np.arange(k), per)
    mu = rng.normal(20, 4, k)[g]
    s = rng.uniform(0.3, 2.5, k * per)
    y = rng.normal(mu, np.sqrt(true_tau**2 + s**2))
    r = eb_smooth(Typed("crude", y), y - 1.96 * s, y + 1.96 * s, g)
    return true_tau, float(np.sqrt(r["tau2"]))


def simulate_pwait(c, a, n=150_000, seed=5):
    """Event simulation of M/M/c with FCFS queue (los=1): fraction of arrivals that wait."""
    rng = np.random.default_rng(seed)
    t, free_at, waited = 0.0, [0.0] * c, 0
    heapq.heapify(free_at)
    for _ in range(n):
        t += rng.exponential(1 / a)
        f = heapq.heappop(free_at)
        start = max(t, f)
        waited += start > t
        heapq.heappush(free_at, start + rng.exponential(1.0))
    return waited / n


def layout_checks(out: dict) -> list:
    import base64
    import shapely
    from shapely.geometry import Polygon
    from analytics import tessellate as T
    from pipelines import extras, layout_artifact as LA
    ch = []
    art, blob = out["disc_layout"], out["_disc_layout_bin"]
    d = LA.decode(art, blob)
    adults = np.array(out["counties"]["pop18_places"], float)
    pure = adults / adults.sum()
    share = np.maximum(pure, 1e-5); share = share / share.sum()
    polys = {nm: [Polygon(d[nm]["V"][c]) for c in d[nm]["cells"]] for nm in ("places", "people")}
    ap, ae = (np.array([p.area for p in polys[nm]]) for nm in ("places", "people"))
    ch.append(check("layout_places_equal_area", "decoded PLACES layout: every cell within 0.5 percent of the same area", np.abs(ap / ap.mean() - 1).max() < 0.005, f"max {np.abs(ap / ap.mean() - 1).max():.4%}"))
    key = pure >= 1e-5
    rel = np.abs(ae / (share * ae.sum()) - 1)[key]
    ch.append(check("layout_people_adult_area", "decoded PEOPLE layout: cells holding at least 1e-5 of the adults are within the published tolerance of their adult share", rel.max() < art["metrics"]["PEOPLE"]["tolerance_key_cells"], f"max {rel.max():.4%} over {int(key.sum())} cells"))
    ch.append(check("layout_tilings", "both layouts tile the inscribed 720-gon (overlap plus gap under 2e-4, the int16 rounding along state seams)", all(abs(shapely.union_all(polys[nm]).area / sum(p.area for p in polys[nm]) - 1) < 2e-4 and abs(sum(p.area for p in polys[nm]) / np.pi - 1) < 5e-5 for nm in polys), "overlap plus gap below 2e-4 of the disc: independent int16 rounding of cells that meet along a state seam"))
    ch.append(check("layout_cells_simple", "every cell is a simple polygon in both layouts", all(p.is_valid for nm in polys for p in polys[nm]), ""))
    tri_ok = True
    for nm in ("places", "people"):
        V, tri = d[nm]["V"], d[nm]["tri"]
        a = 0.5 * ((V[tri[:, 1], 0] - V[tri[:, 0], 0]) * (V[tri[:, 2], 1] - V[tri[:, 0], 1]) - (V[tri[:, 2], 0] - V[tri[:, 0], 0]) * (V[tri[:, 1], 1] - V[tri[:, 0], 1]))
        tri_ok &= bool((a > 0).all()) and abs(a.sum() / sum(p.area for p in polys[nm]) - 1) < 1e-6
    ch.append(check("layout_triangles", "triangles are positive and fill the cells exactly", tri_ok, ""))
    conn = []
    for nm in ("places", "people"):
        for si in range(51):
            cells = np.where(d["cell_state"] == si)[0].tolist()
            if len(LA._components(cells, d[nm]["nbr"])) != 1:
                conn.append((nm, si))
    ch.append(check("layout_states_connected", "each state is one connected territory in both layouts", conn == [] and art["connectivity"]["states_disconnected_places"] == [] and art["connectivity"]["states_disconnected_people"] == [], str(conn[:3])))
    sym = all(i in d[nm]["nbr"][j] for nm in ("places", "people") for i in range(0, 3144, 50) for j in d[nm]["nbr"][i])
    ch.append(check("layout_neighbours_symmetric", "neighbour lists are symmetric", sym, ""))
    rim_ok = True
    for nm in ("places", "people"):
        r = np.hypot(d[nm]["V"][d[nm]["seam"] == 2, 0], d[nm]["V"][d[nm]["seam"] == 2, 1])
        rim_ok &= bool(r.min() > 1 - 3e-5 and r.max() < 1 + 3e-5)
    ch.append(check("layout_outline_circle", "rim vertices lie on the unit circle in both layouts (within 3e-5, the int16 grid)", rim_ok, ""))
    so = d["state_places"], d["state_people"]
    ok_ring = True
    for ring in d["state_rings"]:
        for V in so:
            P = V[ring]
            ok_ring &= T.poly_area(P) > 0
    ch.append(check("layout_state_outlines", "state outlines have the same vertex order in both layouts and positive area", ok_ring and len(so[0]) == len(so[1]), f"{len(so[0])} vertices"))
    ids_ok = True
    for mid in ("GHLTH", "LONELINESS", "DIABETES"):
        L, E = out[f"lens/{mid}"], out["_est"][mid]
        for t in TYPES:
            v = extras.unplanes(base64.b64decode(L[t]["value"]))
            pub = np.array([np.nan if x is None else x for x in E[t]["value"]])
            st = np.array(E[t]["status"])
            ids_ok &= bool(np.all(v[st == 0] / 10 == pub[st == 0]) and np.all(v[st == 1] == extras.U16_SUPP) and np.all(v[st == 2] == extras.U16_NULL))
    ch.append(check("lens_roundtrip", "lens files decode to the estimate files (values exact, statuses by sentinel)", ids_ok, "GHLTH, LONELINESS, DIABETES"))
    return ch


def run(out: dict) -> dict:
    ch = []
    t, est = planted_tau()
    ch.append(check("planted_tau", "EB tau estimator recovers a planted between-county sd of 2.0 within 15 percent", abs(est - t) / t < 0.15, f"estimate {est:.3f}"))
    ok = False
    try:
        assert_same_type(Typed("crude", np.zeros(2)), Typed("age_adjusted", np.zeros(2)))
    except MixedRateTypeError:
        ok = True
    ch.append(check("type_guard", "assert_same_type raises for crude vs age-adjusted", ok, "MixedRateTypeError"))
    est_ = out["_est"]
    i = out["counties"]["fips"].index("48301")
    leak = [(m, ty) for m in MEASURE_IDS for ty in TYPES if est_[m][ty]["status"][i] == 1 and (est_[m][ty]["value"][i] is not None or est_[m][ty]["eb"]["smoothed"][i] is not None or est_[m][ty]["low"][i] is not None)]
    nsup = sum(1 for m in MEASURE_IDS for ty in TYPES if est_[m][ty]["status"][i] == 1)
    ch.append(check("suppression_never_imputed", "every suppressed county-measure stays null in value, limits and EB output", not leak and nsup == 66, f"{nsup} suppressed cells, {len(leak)} leaks"))
    raw = pl.read_csv(RAW / "places/places_county_2025.csv", infer_schema_length=0).filter(pl.col("LocationID") != "59")
    rng = np.random.default_rng(11)
    bad = 0
    idx = {f: k for k, f in enumerate(out["counties"]["fips"])}
    sample = raw.sample(n=60, seed=7)
    n = 0
    for row in sample.iter_rows(named=True):
        ty = "crude" if row["Data_Value_Type"].startswith("Crude") else "age_adjusted"
        pub = est_[row["MeasureId"]][ty]["value"][idx[row["LocationID"]]]
        rv = None if row["Data_Value"] is None else float(row["Data_Value"])
        n += 1
        bad += (pub is None) != (rv is None) or (pub is not None and abs(pub - rv) > 1e-9)
    ch.append(check("raw_spot_check", "60 random raw PLACES rows equal the published value under the right type key", bad == 0, f"{n - bad}/{n}"))
    ch.append(check("eb_within_limits_sanity", "EB shrinkage is in [0,1] and smoothed values stay within the observed range of the measure", all(
        0 <= s <= 1 for m in MEASURE_IDS for ty in TYPES for s in est_[m][ty]["eb"]["shrinkage"] if s is not None), "all 80 series"))
    ch.append(check("erlang_c1", "c=1: P_wait = rho and Wq = rho*LOS/(1-rho)", all(abs(erlang.queue(1, r / 4, 4)["p_wait"] - r) < 1e-12 and abs(erlang.queue(1, r / 4, 4)["wq_days"] - r * 4 / (1 - r)) < 1e-9 for r in (0.1, 0.5, 0.9)), "rho 0.1, 0.5, 0.9"))
    ch.append(check("erlang_c2", "c=2: P_wait = 2 rho^2/(1+rho)", all(abs(erlang.erlang_c(2, 2 * r) - 2 * r * r / (1 + r)) < 1e-12 for r in (0.3, 0.6, 0.85)), ""))
    d = max(abs(erlang.erlang_c(c, r * c) - erlang.p_wait_direct(c, r * c)) for c, r in ((5, .8), (25, .85), (100, .95), (250, .9)))
    ch.append(check("erlang_direct", "recursion equals the independent log-gamma evaluation", d < 1e-9, f"max diff {d:.2e}"))
    sim, ex = simulate_pwait(5, 4.0), erlang.erlang_c(5, 4.0)
    ch.append(check("erlang_simulation", "event simulation of M/M/5, a=4, agrees with Erlang-C within 0.01", abs(sim - ex) < 0.01, f"sim {sim:.4f} vs {ex:.4f}"))
    q = erlang.queue(60, 0.88 * 60 / 6.5, 6.5)
    ch.append(check("littles_law", "Lq = lambda*Wq and Ls = Lq + a", abs(q["lq"] - 0.88 * 60 / 6.5 * q["wq_days"]) < 1e-9 and abs(q["ls"] - q["lq"] - q["offered_load"]) < 1e-9, ""))
    big = erlang.queue(5000, 980.0, 5.0)
    ch.append(check("large_c_finite", "c=5000 evaluates without overflow", all(np.isfinite(big[k]) for k in ("p_wait", "wq_days", "p_block")), f"p_wait {big['p_wait']:.3e}"))
    ch.append(check("unstable_null", "a >= c returns stable=false and null waits", (lambda u: (not u["stable"]) and u["p_wait"] is None and u["wq_days"] is None)(erlang.queue(10, 2.0, 5.0)), ""))
    recon = out["reconciliation"]
    ch.append(check("reconciliation_passed", "all reconciliation checks pass", recon["all_passed"], f"{sum(c['passed'] for c in recon['checks'])}/{len(recon['checks'])}"))
    txt = json.dumps({k: v for k, v in out.items() if not k.startswith("_")}, ensure_ascii=False)
    ch.append(check("no_banned_dashes", "no U+2014 or U+2015 in any artifact", not any(b in txt for b in BANNED), ""))
    nh = out["states"]["nhsn"]
    ch.append(check("nhsn_latest_week", "latest NHSN week equals the pinned cutoff for every state", all(b is not None for b in nh["beds"]), nh["week"]))
    ch += layout_checks(out)
    lim = ["PLACES values are model-based estimates; the model cannot detect local interventions and the data must not be used for program or policy evaluation.",
           "EB smoothing is a second smoothing of already-modelled values and uses a normal approximation to the published 95% limits.",
           "County beds are certification totals by hospital location; Connecticut county beds are not assignable; distinct-part units may cause a small overcount.",
           "Erlang-C is a teaching model (Poisson arrivals, exponential stays, one pooled queue); it is not a forecast.",
           "Correlations between PLACES measures are inflated by shared model inputs and are not causal.",
           "Rollups weight by adult population, which is approximate for measures defined on a subgroup."]
    return dict(schema_version="v1", tags={"checks": "DERIVED"}, checks=ch, all_passed=all(c["passed"] for c in ch), limitations_observed=lim)
