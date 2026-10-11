"""DR-3 lens files, DR-4 chips, DR-5 wide-CI counts, DR-6 facts, DR-7 controls, DR-8 S05 pairs, DR-9 flag, DR-10 week strip, DR-11 absence reason."""
import base64
import gzip
import json

import numpy as np
import pytest

from pipelines import extras
from pipelines.common import MEASURE_IDS, PUBLIC, TYPES

pytestmark = pytest.mark.slow


def lens(m):
    return json.loads((PUBLIC / "lens" / f"{m}.json").read_text())


def est(m):
    return json.loads((PUBLIC / "estimates" / f"{m}.json").read_text())


def test_lens_size_budget():
    for m in MEASURE_IDS:
        assert len(gzip.compress((PUBLIC / "lens" / f"{m}.json").read_bytes())) <= 25_000, m


@pytest.mark.parametrize("m", ["GHLTH", "LONELINESS", "TEETHLOST"])
def test_lens_decodes_to_estimates(m):
    L, E = lens(m), est(m)
    for t in TYPES:
        s = np.array(E[t]["status"])
        v = extras.unplanes(base64.b64decode(L[t]["value"]))
        pub = np.array([np.nan if x is None else x for x in E[t]["value"]])
        assert (v[s == 0] / 10 == pub[s == 0]).all() and (v[s == 1] == extras.U16_SUPP).all() and (v[s == 2] == extras.U16_NULL).all()
        dl = extras.unplanes(base64.b64decode(L[t]["eb_delta"])).view(np.int16)
        smp = np.array([np.nan if x is None else x for x in E[t]["eb"]["smoothed"]])
        ok = np.isfinite(smp)
        assert np.abs((v[ok] / 10 + dl[ok] / 100) - smp[ok]).max() < 0.0051 and (dl[~ok] == 0).all()
        sh = np.frombuffer(base64.b64decode(L[t]["eb_shrinkage"]), dtype=np.uint8)
        shp = np.array([np.nan if x is None else x for x in E[t]["eb"]["shrinkage"]])
        assert np.abs(sh[ok] / 254 - shp[ok]).max() < 0.003 and (sh[~ok] == 0).all()
        bits = np.unpackbits(np.frombuffer(base64.b64decode(L[t]["wide_ci"]), dtype=np.uint8), bitorder="little")[:3144]
        assert (bits == np.array(E[t]["wide_ci"])).all()
        # decile position is exact from the value and the knots shipped in the file
        pos = extras.decile_position(v[s == 0] / 10, L[t]["min"], L[t]["deciles"], L[t]["max"])
        order = np.argsort(v[s == 0], kind="stable")
        assert (np.diff(pos[order]) >= -1e-12).all() and pos.min() >= 0 and pos.max() <= 10 and abs(pos[v[s == 0] / 10 == L[t]["min"]].max()) < 1e-9


def test_chips_come_from_artifacts():
    chips = json.loads((PUBLIC / "meta.json").read_text())["tag_chips"]
    assert chips["places_estimate"] == "OBSERVED · MODEL-BASED ESTIMATE" and chips["eb_smoothed"].startswith("DERIVED") and chips["queue"].startswith("SIMULATED")


def test_wide_ci_counts_per_measure():
    for m in json.loads((PUBLIC / "measures.json").read_text())["measures"]:
        e = est(m["id"])
        for t in TYPES:
            assert m["wide_ci"][t] == sum(e[t]["wide_ci"])
            w = [h - l for l, h, s in zip(e[t]["low"], e[t]["high"], e[t]["status"]) if s == 0]
            assert abs(m["ci_width_median"][t] - np.median(w)) < 0.006


def test_facts_additions():
    f = json.loads((PUBLIC / "facts.json").read_text())
    F, R = f["facts"], f["records"]
    c = json.loads((PUBLIC / "counties.json").read_text())
    pop18 = np.array(c["pop18_places"], float)
    assert F["adults_total"]["value"] == int(pop18.sum()) == 262083034
    assert F["adults_ky_pa"]["value"] == 13841937 and F["adults_social_needs_not_published"]["value"] == 76483777
    assert R["featured_measures"]["value"] == ["GHLTH", "DEPRESSION", "DIABETES", "LONELINESS"]
    h = R["hero_county"]["value"]
    assert h["gap_points"] >= 3 and c["pop_class"][h["index"]] == 3 and c["fips"][h["index"]] == h["fips"]
    order = np.sort(pop18)[::-1]
    n = F["top_n_half_adults"]["value"]
    assert order[:n].sum() >= 0.5 * pop18.sum() > order[:n - 1].sum()
    mv = R["rank_movers_ghlth"]["value"]
    assert mv["n"] == len(mv["fips"]) and mv["moves_up_in_rank"] + mv["moves_down_in_rank"] == mv["n"] and "MOVE" in mv["pattern"]
    assert F["counties_beds_total_zero"]["value"] == sum(1 for b in c["beds_total"] if b == 0)
    assert len(R["beds_per_1000_deciles"]["value"]) == 9
    assert R["default_state_s06"]["value"] in json.loads((PUBLIC / "states.json").read_text())["abbr"]


def test_queue_controls():
    cm = json.loads((PUBLIC / "capacity_model.json").read_text())
    v = json.loads((PUBLIC / "capacity_test_vectors.json").read_text())
    ids = {x["id"] for x in v["vectors"]}
    assert len(cm["selfcheck_vector_ids"]) == 5 and set(cm["selfcheck_vector_ids"]) <= ids
    for k, d in cm["controls"].items():
        assert d["min"] <= cm["defaults"][k] <= d["max"] and d["step"] > 0
    assert cm["defaults"]["c"] == 93


def test_s05_pairs_recomputed_from_lens():
    corr = json.loads((PUBLIC / "correlations.json").read_text())
    meas = {m["id"]: m for m in json.loads((PUBLIC / "measures.json").read_text())["measures"]}
    for t in TYPES:
        rows = corr["s05_pairs"][t]
        assert [r["role"] for r in rows] == ["strong_positive", "strong_negative", "near_zero"]
        assert rows[0]["rho"] > 0.5 and rows[1]["rho"] < -0.5 and abs(rows[2]["rho"]) < 0.1
        for r in rows:
            assert r["n"] >= corr["s05_floor_n"] and r["concordant"] + r["discordant"] == r["n"]
            a, b = lens(r["a"])[t], lens(r["b"])[t]
            va, vb = extras.unplanes(base64.b64decode(a["value"])), extras.unplanes(base64.b64decode(b["value"]))
            ok = (va < 65534) & (vb < 65534)
            ab = (va[ok] / 10 > meas[r["a"]]["distribution"][t]["median"]) == (vb[ok] / 10 > meas[r["b"]]["distribution"][t]["median"])
            assert int(ab.sum()) == r["concordant"]                      # the client recomputes the same count from the lens files
            i, j = corr["measure_ids"].index(r["a"]), corr["measure_ids"].index(r["b"])
            assert corr[t]["rho"][i][j] == r["rho"] and corr[t]["n"][i][j] == r["n"]


def test_rollup_note_flag():
    s = json.loads((PUBLIC / "states.json").read_text())
    assert s["rollup_note_required_with"] == ["age_adjusted_wmean"] and "approximation" in s["rollup_note"].lower() or "not a direct" in s["rollup_note"]


def test_week_strip():
    w = json.loads((PUBLIC / "week_strip.json").read_text())
    cs = json.loads((PUBLIC / "capacity_series.json").read_text())
    assert len(w["weeks"]) == 104 and w["weeks"][-1] == cs["weeks"][-1] and w["weeks"] == cs["weeks"][-104:]
    i, k = w["abbr"].index("CA"), cs["regions"].index("CA")
    for n in range(104):
        b, o = cs["series"]["beds"][k][-104 + n], cs["series"]["occupied"][k][-104 + n]
        assert w["pct_occupied_tenths"][i][n] == (None if not b else round(o / b * 1000))
    assert [b["in_window"] for b in w["breaks"]] == [False, True] and w["breaks"][1]["label"] == "MANDATE RESUMES" and w["breaks"][1]["week_index"] is not None
    assert w["default_state"] in w["abbr"]


def test_absence_reason_is_not_invented():
    a = json.loads((PUBLIC / "meta.json").read_text())["absence_reason"]
    assert a["status"] == "UNVERIFIED" and a["reason"] is None and a["site_text"] == "not in this release" and len(a["checked"]) >= 2
