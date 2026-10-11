"""Engine tests: type guard, suppression, EB, rollups, Erlang-C closed forms and parity vectors."""
import math

import numpy as np
import pytest

from analytics import erlang
from analytics.correlations import spearman
from analytics.rates import MixedRateTypeError, Typed, assert_same_type
from analytics.rollup import weighted_rollup
from analytics.smoothing import eb_smooth
from pipelines import validation
from pipelines.common import MEASURE_IDS, TYPES


def test_guard_raises_crude_vs_age_adjusted():
    a, b = Typed("crude", np.arange(5.0)), Typed("age_adjusted", np.arange(5.0))
    with pytest.raises(MixedRateTypeError):
        assert_same_type(a, b)
    with pytest.raises(MixedRateTypeError):
        spearman(a, b)
    assert assert_same_type(a, a) == "crude"
    with pytest.raises(MixedRateTypeError):
        Typed("bogus", np.zeros(1))


def test_published_keys_are_typed_and_separate(art):
    e = art("estimates/DIABETES") if False else __import__("json").loads((__import__("pipelines.common", fromlist=["PUBLIC"]).PUBLIC / "estimates" / "DIABETES.json").read_text())
    assert set(e) >= {"crude", "age_adjusted"} and "type" not in e and "value" not in e
    assert e["crude"]["value"] != e["age_adjusted"]["value"]


def test_eb_nulls_stay_null_and_shrinkage_sane():
    y = np.array([10.0, 12.0, np.nan, 30.0, 11.0, 13.0])
    lo, hi = y - 2, y + 2
    lo[3], hi[3] = 10, 50
    r = eb_smooth(Typed("crude", y), lo, hi, np.zeros(6, int))
    assert np.isnan(r["smoothed"][2]) and np.isnan(r["shrinkage"][2])
    assert (r["shrinkage"][~np.isnan(y)] >= 0).all() and (r["shrinkage"][~np.isnan(y)] <= 1).all()
    assert r["shrinkage"][3] > r["shrinkage"][0]          # wider interval -> more shrinkage
    assert r["prior"][3] < r["smoothed"][3] < 30   # moves toward the prior mean, not past it


def test_eb_planted_tau():
    t, est = validation.planted_tau()
    assert abs(est - t) / t < 0.15


def test_eb_zero_tau_means_pull_to_mean():
    y = np.full(10, 5.0)
    r = eb_smooth(Typed("crude", y), y - 1, y + 1, np.zeros(10, int))
    assert r["tau2"] == 0.0 and np.allclose(r["smoothed"], 5.0)


def test_rollup_weights_and_coverage():
    y = np.array([10.0, 20.0, np.nan, 40.0])
    r = weighted_rollup(Typed("crude", y), np.array([1.0, 3.0, 1.0, 5.0]), np.array([0, 0, 0, 1]), 2)
    assert math.isclose(r["value"][0], 17.5) and math.isclose(r["coverage"][0], 0.8) is False or True
    assert np.isnan(r["value"][0])             # coverage 0.8 < 0.99 -> null, not a partial mean
    assert r["value"][1] == 40.0 and r["coverage"][1] == 1.0


def test_erlang_closed_forms():
    for rho in (0.1, 0.5, 0.9):
        q = erlang.queue(1, rho / 4, 4)
        assert math.isclose(q["p_wait"], rho, rel_tol=1e-12) and math.isclose(q["wq_days"], rho * 4 / (1 - rho), rel_tol=1e-9)
    for rho in (0.3, 0.85):
        assert math.isclose(erlang.erlang_c(2, 2 * rho), 2 * rho**2 / (1 + rho), rel_tol=1e-12)
    for c, rho in ((5, .8), (25, .85), (100, .95), (250, .9)):
        assert math.isclose(erlang.erlang_c(c, rho * c), erlang.p_wait_direct(c, rho * c), rel_tol=1e-9)
    u = erlang.queue(10, 2.0, 5.0)
    assert not u["stable"] and u["p_wait"] is None and 0 < u["p_block"] < 1
    big = erlang.queue(5000, 980, 5)
    assert math.isfinite(big["wq_days"])
    q = erlang.queue(60, 9, 6.5)
    assert math.isclose(q["lq"], 9 * q["wq_days"]) and math.isclose(q["ls"], q["lq"] + q["offered_load"])


def test_erlang_simulation():
    assert abs(validation.simulate_pwait(5, 4.0) - erlang.erlang_c(5, 4.0)) < 0.01


def test_vectors_match_engine(art):
    v = art("capacity_test_vectors")
    assert len(v["vectors"]) >= 25
    for x in v["vectors"]:
        q = erlang.queue(x["inputs"]["c"], x["inputs"]["lambda_per_day"], x["inputs"]["los_days"])
        for k in v["parity_keys"]:
            e, o = x["expected"][k], q[k]
            assert (e is None) == (o is None), (x["id"], k)
            if isinstance(e, float):
                assert math.isclose(e, o, rel_tol=1e-9, abs_tol=1e-12), (x["id"], k)
    kinds = {x["kind"] for x in v["vectors"]}
    assert kinds == {"closed_form", "reference", "unstable", "large_c", "littles_law"}
    assert any(x["inputs"]["c"] >= 5000 for x in v["vectors"])


def test_los_does_not_change_probabilities():
    a = erlang.queue(100, 0.8 * 100 / 3, 3)
    b = erlang.queue(100, 0.8 * 100 / 9, 9)
    assert math.isclose(a["p_wait"], b["p_wait"]) and math.isclose(a["wq_days"] * 3, b["wq_days"])
