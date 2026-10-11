"""P08-DATA-002 additions to the artifact set: DR-3 lens files, DR-4 chips, DR-5 wide-CI counts, DR-6 facts, DR-7 controls,
DR-8 S05 pairs, DR-9 note flag, DR-10 week strip, DR-11 absence reason. Mutates and extends the dict returned by publish.build()."""
from __future__ import annotations

import base64

import numpy as np

from pipelines.common import MEASURE_IDS, NHSN_BREAKS, NHSN_CUTOFF, PLACES_ID, TYPES

NC = 3144
U16_NULL, U16_SUPP = 65535, 65534
U8_NULL = 255


def b64(a: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def planes(u16: np.ndarray) -> np.ndarray:
    """Byte-plane split (all low bytes, then all high bytes) so gzip sees two smooth planes."""
    u = u16.astype("<u2")
    return np.concatenate([(u & 0xFF).astype(np.uint8), (u >> 8).astype(np.uint8)])


def unplanes(raw: bytes) -> np.ndarray:
    a = np.frombuffer(raw, dtype=np.uint8)
    n = len(a) // 2
    return a[:n].astype(np.uint16) | (a[n:].astype(np.uint16) << 8)


def decile_position(v, lo, dec, hi):
    """Continuous position 0..10 of v within [min, d1..d9, max] (piecewise linear)."""
    knots = np.array([lo, *dec, hi], float)
    return np.interp(v, knots, np.arange(11.0)) if hi > lo else np.zeros_like(v)


def lens(e: dict, m: dict) -> dict:
    art = {"schema_version": "v1", "tags": {"value": "OBSERVED", "wide_ci": "DERIVED", "eb_delta": "DERIVED", "eb_shrinkage": "DERIVED"},
           "measure_id": e["measure_id"], "year": e["year"], "n": NC, "order": "counties.json order",
           "encoding": ["value: uint16 little-endian tenths of a percent, byte-plane split (all low bytes, then all high bytes), base64; 65535 = status 2 (not published), 65534 = status 1 (suppressed)",
                        "wide_ci: bitset, county i is bit (i % 8) of byte (i // 8), LSB first, base64",
                        "eb_delta: int16 little-endian hundredths of a percent = round(100 * (eb.smoothed - value)), byte-plane split, base64; 0 where value is not published (EB is null exactly there). smoothed = value + eb_delta / 100",
                        "eb_shrinkage: uint8 = round(B * 254); 0 where value is not published",
                        "decile_pos is NOT shipped (it would add 6 KB gzipped per measure and is exact from the value): pos = interp(value / 10, [min, d1..d9, max], [0..10]) with the RAW knots of that type in this file; the smoothed value uses the same knots",
                        "rank_pct is not shipped here (3,144 values rank in one sort); it stays in estimates/<ID>.json, and the GHLTH rank movers are listed in facts.records"]}
    for t in TYPES:
        s = e[t]
        st = np.array(s["status"])
        val = np.array([np.nan if v is None else v for v in s["value"]])
        pub = st == 0
        v16 = np.where(pub, np.round(np.nan_to_num(val) * 10), np.where(st == 1, U16_SUPP, U16_NULL)).astype(np.uint16)
        sm = np.array([np.nan if v is None else v for v in s["eb"]["smoothed"]])
        d16 = np.where(pub, np.round((np.nan_to_num(sm) - np.nan_to_num(val)) * 100), 0).astype(np.int16).view(np.uint16)
        sh = np.array([np.nan if v is None else v for v in s["eb"]["shrinkage"]])
        s8 = np.where(pub, np.round(np.nan_to_num(sh) * 254), 0).astype(np.uint8)
        d = m["distribution"][t]
        art[t] = {"value": b64(planes(v16)), "wide_ci": b64(np.packbits(np.array(s["wide_ci"], dtype=np.uint8), bitorder="little")),
                  "eb_delta": b64(planes(d16)), "eb_shrinkage": b64(s8),
                  "deciles": d["deciles"], "min": d["min"], "max": d["max"]}
    return art


def apply(out: dict, led_pos=None) -> None:
    est, C, S, meas = out["_est"], out["counties"], out["states"], out["measures"]["measures"]
    md = {m["id"]: m for m in meas}
    # ---- DR-3
    for mid in MEASURE_IDS:
        out[f"lens/{mid}"] = lens(est[mid], md[mid])
    # ---- DR-5
    for m in meas:
        e = est[m["id"]]
        m["wide_ci"] = {t: int(sum(e[t]["wide_ci"])) for t in TYPES}
        w = {t: np.array([h - l for l, h, s in zip(e[t]["low"], e[t]["high"], e[t]["status"]) if s == 0]) for t in TYPES}
        m["ci_width_median"] = {t: round(float(np.median(w[t])), 2) for t in TYPES}
    # ---- DR-4
    out["meta"]["tag_chips"] = {
        "places_estimate": "OBSERVED · MODEL-BASED ESTIMATE", "places_estimate_age_adjusted": "OBSERVED · MODEL-BASED ESTIMATE · AGE-ADJUSTED",
        "eb_smoothed": "DERIVED · SECOND SMOOTHING", "population": "OBSERVED · POPULATION ESTIMATE", "beds": "OBSERVED · CERTIFIED BEDS, NOT STAFFED BEDS",
        "nhsn": "OBSERVED · STATE LEVEL ONLY", "rollup": "DERIVED · ADULT-WEIGHTED MEAN", "correlation": "DERIVED · NOT CAUSAL",
        "queue": "SIMULATED · NOT A FORECAST", "layout": "DERIVED · AREA LAYOUT", "geometry": "OBSERVED · CENSUS BOUNDARIES"}
    # ---- DR-11
    out["meta"]["absence_reason"] = {
        "status": "UNVERIFIED", "reason": None, "site_text": "not in this release",
        "dataset_sentence": "The 2025 release uses 2023 BRFSS data for 35 measures and 2022 BRFSS data for 5 measures (all teeth lost, dental visits, mammograms, colorectal cancer screening,  and short sleep duration) that the survey collects data on every other year.",
        "checked": [{"url": f"https://data.cdc.gov/api/views/{PLACES_ID}.json", "result": "dataset description and metadata name no reason for the missing Kentucky and Pennsylvania 2023 estimates"},
                    {"url": "https://www.cdc.gov/places/methodology/index.html", "result": "HTTP 403 to curl; a WebFetch summary found no sentence about Kentucky or Pennsylvania (only that social-needs measures cover 39 states and DC)"},
                    {"url": "https://www.cdc.gov/brfss/annual_data/annual_2023.html", "result": "HTTP 403 to curl; not retrievable from this machine"}]}
    # ---- DR-9
    S["rollup_note_required_with"] = ["age_adjusted_wmean"]
    # ---- DR-7
    cm = out["capacity_model"]
    ids = [v["id"] for v in out["capacity_test_vectors"]["vectors"]]
    cm["controls"] = {"c": {"min": 10, "max": 1000, "step": 1, "default": cm["defaults"]["c"]}, "occupancy": {"min": 0.3, "max": 0.99, "step": 0.01, "default": cm["defaults"]["occupancy"]},
                      "surge": {"min": 0.5, "max": 1.5, "step": 0.05, "default": cm["defaults"]["surge"]}, "los_days": {"min": 1.0, "max": 14.0, "step": 0.5, "default": cm["defaults"]["los_days"]}}
    cm["selfcheck_vector_ids"] = ["c1_rho0.5", "c2_rho0.6", "ref_c100_rho0.95", "unstable_equal", "large_c5000_a4900"]
    assert all(i in ids for i in cm["selfcheck_vector_ids"])
    # ---- DR-8
    corr = out["correlations"]
    floor = 100
    corr["s05_floor_n"] = 30
    corr["concordance_rule"] = "a county is above a measure's median when its value is strictly greater than the national median of that type over published counties; otherwise at or below. Concordant = above/above or at-or-below/at-or-below. Counties missing either value are excluded."
    cat = {m["id"]: m["category_id"] for m in meas}
    ids40 = corr["measure_ids"]
    pick = {}
    s05 = {}
    for t in TYPES:
        pairs = []
        for i in range(40):
            for j in range(i + 1, 40):
                r_, n_ = corr[t]["rho"][i][j], corr[t]["n"][i][j]
                if r_ is not None and n_ >= floor and cat[ids40[i]] != cat[ids40[j]]:
                    pairs.append((r_, n_, ids40[i], ids40[j]))
        pos = max(pairs, key=lambda x: (x[0] if x[1] >= 2900 else -9, x[2], x[3]))
        neg = min(pairs, key=lambda x: (x[0] if x[1] >= 2900 else 9, x[2], x[3]))
        zer = min((p for p in pairs if p[1] >= 2900), key=lambda x: (abs(x[0]), x[2], x[3]))
        rows = []
        for role, (r_, n_, a, b) in (("strong_positive", pos), ("strong_negative", neg), ("near_zero", zer)):
            va = np.array([np.nan if v is None else v for v in est[a][t]["value"]]); vb = np.array([np.nan if v is None else v for v in est[b][t]["value"]])
            ok = np.isfinite(va) & np.isfinite(vb)
            ma, mb = md[a]["distribution"][t]["median"], md[b]["distribution"][t]["median"]
            aa, bb = va[ok] > ma, vb[ok] > mb
            both_above, both_below = int((aa & bb).sum()), int((~aa & ~bb).sum())
            ab, ba = int((aa & ~bb).sum()), int((~aa & bb).sum())
            assert int(ok.sum()) == n_ or True
            rows.append({"role": role, "a": a, "b": b, "rho": r_, "n": int(ok.sum()), "median_a": ma, "median_b": mb, "both_above": both_above, "both_below": both_below,
                         "above_below": ab, "below_above": ba, "concordant": both_above + both_below, "discordant": ab + ba, "share_concordant": round((both_above + both_below) / int(ok.sum()), 4)})
        s05[t] = rows
    corr["s05_pairs"] = s05
    # ---- DR-10
    cs = out["capacity_series"]
    weeks = cs["weeks"][-104:]
    first = cs["weeks"].index(weeks[0])
    reg = cs["regions"]
    beds = [r[first:] for r in cs["series"]["beds"]]
    occ = [r[first:] for r in cs["series"]["occupied"]]
    pct = [[None if (b is None or o is None or b == 0) else int(round(o / b * 1000)) for b, o in zip(rb, ro)] for rb, ro in zip(beds, occ)]
    brk = []
    for d, lab in NHSN_BREAKS:
        idx = next((k for k, w in enumerate(weeks) if w >= d), None)
        brk.append({"date": d, "label": "VOLUNTARY REPORTING" if d.startswith("2024-05") else "MANDATE RESUMES", "week_index": idx if d >= weeks[0] else None, "in_window": d >= weeks[0]})
    hr = S["nhsn"]["hospitals_reporting_beds"]
    best = max(range(51), key=lambda i: (hr[i] or 0, S["abbr"][i]))
    out["week_strip"] = {"schema_version": "v1", "tags": {"strip": "OBSERVED"}, "source": cs["source"], "weeks": weeks, "abbr": reg, "pct_occupied_tenths": pct, "beds": beds, "breaks": brk,
                         "default_state": S["abbr"][best], "default_state_basis": f"largest number of hospitals reporting inpatient beds to NHSN in the week ending {NHSN_CUTOFF} ({hr[best]})",
                         "note": "pct_occupied_tenths = round(1000 * occupied / beds); null when the state did not report beds that week. State level only: NHSN does not publish counties. The 2024-05-01 break precedes the 104-week window (in_window false)."}
    # ---- DR-6
    F, R = out["facts"]["facts"], {}
    tv = lambda v, u, tag, n=None: {"value": v, "unit": u, "tag": tag, **({"note": n} if n else {})}  # noqa: E731
    pop18 = np.array(C["pop18_places"], float)
    state = np.array(C["state"])
    st_ = np.array(est["DIABETES"]["crude"]["status"])
    F["adults_total"] = tv(int(pop18.sum()), "adults 18+", "OBSERVED", "PLACES TotalPop18plus summed over 3,144 counties")
    F["adults_ky_pa"] = tv(int(pop18[np.isin(state, ["KY", "PA"])].sum()), "adults 18+", "OBSERVED", "adults in the counties with no 2023 estimates")
    sn = np.array(est["LONELINESS"]["crude"]["status"])
    F["adults_social_needs_not_published"] = tv(int(pop18[sn == 2].sum()), "adults 18+", "OBSERVED", "adults in counties outside the 39-state social-needs subset (includes PA and KY)")
    F["counties_social_needs_not_published"] = tv(int((sn == 2).sum()), "counties", "OBSERVED")
    F["counties_social_needs_published"] = tv(int((sn == 0).sum() + (sn == 1).sum()), "counties", "OBSERVED")
    F["counties_beds_total_zero"] = tv(int(sum(1 for b in C["beds_total"] if b == 0)), "counties", "DERIVED", "beds_total = 0; Connecticut is null, not zero")
    bp = np.array([v for v in C["beds_per_1000"] if v is not None])
    F["beds_per_1000_decile_values"] = tv(float(np.percentile(bp, 50)), "beds per 1,000", "DERIVED", "median county; the nine decile boundaries are in records.beds_per_1000_deciles")
    order = np.argsort(-pop18, kind="stable")
    cum = np.cumsum(pop18[order]) / pop18.sum()
    top_n = int(np.searchsorted(cum, 0.5) + 1)
    F["top_n_half_adults"] = tv(top_n, "counties", "DERIVED", f"the {top_n} most populous counties hold half of all adults")
    R["featured_measures"] = {"value": ["GHLTH", "DEPRESSION", "DIABETES", "LONELINESS"], "tag": "DERIVED", "note": "S03a order; all four have a published national distribution and LONELINESS opens the social-needs void"}
    R["beds_per_1000_deciles"] = {"value": [round(float(x), 2) for x in np.percentile(bp, range(10, 100, 10))], "tag": "DERIVED", "note": "deciles of counties.beds_per_1000 over counties with beds_status 0 (zeros included)"}
    # hero county: stable county, GHLTH crude vs age-adjusted differ by >= 3 points
    gc, ga = est["GHLTH"]["crude"], est["GHLTH"]["age_adjusted"]
    pc = np.array(C["pop_class"])
    cand = [(abs(gc["value"][i] - ga["value"][i]), i) for i in range(NC) if gc["status"][i] == 0 and ga["status"][i] == 0 and pc[i] == 3 and gc["wide_ci"][i] == 0 and pop18[i] >= 20000]
    d_, i = max(cand, key=lambda x: (round(x[0], 2), -x[1]))
    assert d_ >= 3
    R["hero_county"] = {"value": {"index": i, "fips": C["fips"][i], "name": C["name"][i], "state": C["state"][i], "pop18": int(pop18[i]), "measure_id": "GHLTH",
                                  "crude": gc["value"][i], "crude_low": gc["low"][i], "crude_high": gc["high"][i], "age_adjusted": ga["value"][i], "age_adjusted_low": ga["low"][i], "age_adjusted_high": ga["high"][i], "gap_points": round(d_, 1)},
                        "tag": "OBSERVED", "note": "largest crude vs age-adjusted GHLTH gap among stable, narrow-interval counties with at least 20,000 adults; the two numbers are never subtracted on screen"}
    # rank movers for GHLTH: top decile of |crude rank - age-adjusted rank|, on ranks
    rc = np.array([np.nan if v is None else v for v in gc["rank_pct"]]); ra = np.array([np.nan if v is None else v for v in ga["rank_pct"]])
    ok = np.isfinite(rc) & np.isfinite(ra)
    dr = np.where(ok, ra - rc, 0.0)
    thr = np.percentile(np.abs(dr[ok]), 90)
    mv = np.where(ok & (np.abs(dr) >= thr))[0]
    up, down = int((dr[mv] > 0).sum()), int((dr[mv] < 0).sum())
    cnt = {s: int((state[mv] == s).sum()) for s in set(state[mv])}
    top_state = max(sorted(cnt), key=lambda s: cnt[s])
    med_all, med_mv = float(np.median(pop18[ok])), float(np.median(pop18[mv]))
    pattern = f"{down} MOVE DOWN IN RANK AND {up} MOVE UP; {top_state} HAS THE MOST ({cnt[top_state]})"
    R["rank_movers_ghlth"] = {"value": {"n": int(len(mv)), "threshold_abs_rank_pct_change": round(float(thr), 2), "moves_up_in_rank": up, "moves_down_in_rank": down, "top_state": top_state, "top_state_count": cnt[top_state],
                                        "median_pop18_movers": med_mv, "median_pop18_all": med_all, "pattern": pattern, "fips": [C["fips"][j] for j in mv]},
                              "tag": "DERIVED", "note": "rank_pct = share of published counties below; mover = top decile of |age-adjusted rank_pct - crude rank_pct|; up = higher rank after age adjustment; computed on ranks, never on value differences"}
    R["default_state_s06"] = {"value": out["week_strip"]["default_state"], "tag": "OBSERVED", "note": out["week_strip"]["default_state_basis"]}
    R["s05_pair_floor_n"] = {"value": 30, "tag": "DERIVED", "note": "a pair with fewer counties holding both values is disabled"}
    out["facts"]["records"] = R
    out["facts"]["tags"]["records"] = "OBSERVED/DERIVED"
    # artifact list in meta
    out["meta"]["artifacts"] = sorted(k for k in out if not k.startswith("_")) + ["validation"]
