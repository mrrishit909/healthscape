"""Staged density-equalising cartogram of a planar subdivision inside the unit disc (no-flux circular boundary).

stages: target areas move geometrically from the current areas to the targets. Each stage is one Moser flow on a grid (smooth, exact
for the blurred density) followed by repair of tiny loops and a vertex-level Levenberg-Marquardt polish that keeps every cell simple.
"""
from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter

from analytics import tessellate as T
from analytics.flow import Disc, moser
from pipelines.layout import _owner


def cartogram(V, cells, rim_ids, target, stages=12, n=512, sigma=0.7, lm_iters=15, floor_share=1e-4, passes=1, smooth=0.0, lg=lambda *a: None):
    disc = Disc(n)
    P = np.stack([disc.X[disc.mask], disc.Y[disc.mask]], 1)
    total = T.cell_areas(V, cells).sum()
    a0 = T.cell_areas(V, cells)
    tg = target / target.sum() * total
    for k in range(1, stages + 1):
        s = k / stages
        ts = a0 ** (1 - s) * tg**s
        ts = ts / ts.sum() * total
        for _ in range(passes):
            owner = _owner(P, V, cells)
            dens = ts / np.maximum(T.cell_areas(V, cells), 1e-9 * total)
            g = np.zeros((n, n)); g[disc.mask] = dens[owner]
            g = gaussian_filter(np.log(np.where(disc.mask, g, 1.0)), sigma)
            Vn = moser(disc, np.exp(g[disc.mask]), V)
            Vn[rim_ids] /= np.hypot(Vn[rim_ids, 0], Vn[rim_ids, 1])[:, None]
            Vn = T.collapse_loops(Vn, cells, rim_ids)
            V = Vn
        V, r = T.refine_areas(V, cells, ts, rim_ids, floor=floor_share * total, iters=lm_iters, simple=True, freeze=True, smooth=smooth)
        lg(f"  stage {k}/{stages} invalid {T.n_invalid(V, cells)} rel err p50/p99/max", np.percentile(np.abs(r), [50, 99, 100]).round(5).tolist())
    return V, r
