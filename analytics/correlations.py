"""Spearman correlations between measures across counties, pairwise complete. Crude and age-adjusted are never mixed."""
from __future__ import annotations

import numpy as np
from scipy.stats import spearmanr

from analytics.rates import Typed, assert_same_type


def spearman(a: Typed, b: Typed, min_n: int = 30) -> tuple[float | None, int]:
    assert_same_type(a, b)
    m = np.isfinite(a.values) & np.isfinite(b.values)
    n = int(m.sum())
    if n < min_n or np.ptp(a.values[m]) == 0 or np.ptp(b.values[m]) == 0:
        return None, n
    return float(spearmanr(a.values[m], b.values[m])[0]), n


def matrix(series: dict[str, Typed]) -> tuple[list[str], list[list], list[list]]:
    ids = sorted(series)
    rho = [[None] * len(ids) for _ in ids]
    nn = [[0] * len(ids) for _ in ids]
    for i, a in enumerate(ids):
        for j, b in enumerate(ids):
            if j < i:
                rho[i][j], nn[i][j] = rho[j][i], nn[j][i]
            else:
                rho[i][j], nn[i][j] = spearman(series[a], series[b])
    return ids, rho, nn
