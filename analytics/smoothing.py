"""Empirical-Bayes (normal-normal) smoothing of county prevalence estimates, grouped by state.

Model: y_i ~ N(theta_i, s_i^2) with s_i from the published 95% limits, theta_i ~ N(mu_g(i), tau^2), mu_g = precision-weighted
state mean, tau^2 pooled across states (DerSimonian-Laird moment estimator generalised to group means). Closed form, no RNG.
Shrinkage B_i = s_i^2 / (s_i^2 + tau^2); smoothed_i = B_i * mu_g + (1 - B_i) * y_i; posterior variance = B_i * tau^2.
PLACES values are already model-based, so this is a SECOND smoothing; it is published as DERIVED beside the raw estimate.
Null (suppressed or not published) inputs stay null: nothing is imputed.
"""
from __future__ import annotations

import numpy as np

from analytics.rates import Typed

Z95 = 1.959963984540054
S_MIN = 0.05  # limits are rounded to 0.1, so a zero-width interval is a rounding artefact; floor the standard error


def se_from_limits(low, high):
    return np.maximum((np.asarray(high, float) - np.asarray(low, float)) / (2 * Z95), S_MIN)


def estimate_tau2(y, s, g) -> float:
    """Pooled within-group DL estimator. y, s, g: arrays of finite values for published counties; g = integer group codes."""
    w = 1.0 / s**2
    q, sw, sw2_over, ngroups = 0.0, w.sum(), 0.0, 0
    for k in np.unique(g):
        m = g == k
        wk, yk = w[m], y[m]
        mu = (wk * yk).sum() / wk.sum()
        q += (wk * (yk - mu) ** 2).sum()
        sw2_over += (wk**2).sum() / wk.sum()
        ngroups += 1
    df = len(y) - ngroups
    denom = sw - sw2_over
    return float(max(0.0, (q - df) / denom)) if denom > 0 and df > 0 else 0.0


def eb_smooth(est: Typed, low: np.ndarray, high: np.ndarray, group: np.ndarray) -> dict:
    """est.values has NaN where not published. Returns arrays aligned to est.values (NaN where input is NaN) plus tau2."""
    y = est.values.astype(float)
    ok = np.isfinite(y) & np.isfinite(low) & np.isfinite(high)
    out = {k: np.full(y.shape, np.nan) for k in ("smoothed", "shrinkage", "sd", "prior")}
    if ok.sum() < 3:
        return {**out, "tau2": 0.0}
    s = se_from_limits(low[ok], high[ok])
    yy, gg = y[ok], group[ok]
    tau2 = estimate_tau2(yy, s, gg)
    w = 1.0 / (s**2 + tau2)
    mu = np.empty_like(yy)
    for k in np.unique(gg):
        m = gg == k
        mu[m] = (w[m] * yy[m]).sum() / w[m].sum()
    b = s**2 / (s**2 + tau2)
    out["smoothed"][ok] = b * mu + (1 - b) * yy
    out["shrinkage"][ok] = b
    out["sd"][ok] = np.sqrt(b * tau2)
    out["prior"][ok] = mu
    return {**out, "tau2": tau2}
