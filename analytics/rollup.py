"""County -> state roll-ups. Weighted mean of county prevalence by adult (18+) population; coverage = share of adults in published counties."""
from __future__ import annotations

import numpy as np

from analytics.rates import Typed

MIN_COVERAGE = 0.99  # suppressed Loving County TX (43 people) is 0.0002 of Texas; PA/KY are 0 for 2023 measures


def weighted_rollup(est: Typed, weight: np.ndarray, groups: np.ndarray, n_groups: int) -> dict:
    """est.values NaN where not published. Returns per-group value (NaN when coverage < MIN_COVERAGE) and coverage."""
    y = est.values.astype(float)
    ok = np.isfinite(y)
    num = np.zeros(n_groups)
    den = np.zeros(n_groups)
    tot = np.zeros(n_groups)
    np.add.at(tot, groups, weight)
    np.add.at(num, groups[ok], (weight * y)[ok])
    np.add.at(den, groups[ok], weight[ok])
    cov = np.divide(den, tot, out=np.zeros(n_groups), where=tot > 0)
    val = np.divide(num, den, out=np.full(n_groups, np.nan), where=den > 0)
    val[cov < MIN_COVERAGE] = np.nan
    return {"value": val, "coverage": cov}
