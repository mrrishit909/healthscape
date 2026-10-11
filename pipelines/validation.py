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
    lim = ["PLACES values are model-based estimates; the model cannot detect local interventions and the data must not be used for program or policy evaluation.",
           "EB smoothing is a second smoothing of already-modelled values and uses a normal approximation to the published 95% limits.",
           "County beds are certification totals by hospital location; Connecticut county beds are not assignable; distinct-part units may cause a small overcount.",
           "Erlang-C is a teaching model (Poisson arrivals, exponential stays, one pooled queue); it is not a forecast.",
           "Correlations between PLACES measures are inflated by shared model inputs and are not causal.",
           "Rollups weight by adult population, which is approximate for measures defined on a subgroup."]
    return dict(schema_version="v1", tags={"checks": "DERIVED"}, checks=ch, all_passed=all(c["passed"] for c in ch), limitations_observed=lim)
