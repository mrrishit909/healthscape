"""Gastner-Newman density-equalising flow on the unit disc with a no-flux (Neumann) boundary.

A pixel grid covers [-1,1]^2; only pixels inside the disc carry density, and the 5-point Laplacian has no links to outside
pixels, so no mass crosses the circle. Points are advected by v = -grad(rho)/rho; boundary points are re-projected onto the
circle, so the outline stays a circle. Deterministic (no RNG).
"""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
from scipy.ndimage import distance_transform_edt
from scipy.sparse.linalg import splu


class Disc:
    def __init__(self, n: int = 384):
        self.n = n
        self.h = 2.0 / n
        c = (np.arange(n) + 0.5) * self.h - 1.0
        self.c = c
        X, Y = np.meshgrid(c, c, indexing="ij")
        self.X, self.Y = X, Y
        self.mask = X**2 + Y**2 <= 1.0
        self.idx = -np.ones((n, n), dtype=np.int64)
        self.idx[self.mask] = np.arange(self.mask.sum())
        self.N = int(self.mask.sum())
        rows, cols = [], []
        for di, dj in ((1, 0), (0, 1)):
            a = self.mask[: n - di, : n - dj] & self.mask[di:, dj:]
            ia, ib = self.idx[: n - di, : n - dj][a], self.idx[di:, dj:][a]
            rows += [ia, ib]
            cols += [ib, ia]
        r, c_ = np.concatenate(rows), np.concatenate(cols)
        A = sp.csr_matrix((np.ones(len(r)), (r, c_)), shape=(self.N, self.N))
        deg = np.asarray(A.sum(1)).ravel()
        self.Lap = (A - sp.diags(deg)) / self.h**2   # graph Laplacian: sum over inside neighbours only (no-flux)
        self._near = distance_transform_edt(~self.mask, return_indices=True, return_distances=False)

    def to_grid(self, f: np.ndarray) -> np.ndarray:
        g = np.zeros((self.n, self.n))
        g[self.mask] = f
        return g[tuple(self._near)]   # outside pixels take the nearest inside value (zero normal gradient)

    def velocity_fields(self, f: np.ndarray):
        g = self.to_grid(f)
        gx, gy = np.gradient(g, self.h, edge_order=1)
        return -gx / g, -gy / g

    def sample(self, F: np.ndarray, p: np.ndarray) -> np.ndarray:
        u = (p[:, 0] + 1.0) / self.h - 0.5
        v = (p[:, 1] + 1.0) / self.h - 0.5
        i0 = np.clip(np.floor(u).astype(int), 0, self.n - 2)
        j0 = np.clip(np.floor(v).astype(int), 0, self.n - 2)
        fu, fv = np.clip(u - i0, 0, 1), np.clip(v - j0, 0, 1)
        return (F[i0, j0] * (1 - fu) * (1 - fv) + F[i0 + 1, j0] * fu * (1 - fv) + F[i0, j0 + 1] * (1 - fu) * fv + F[i0 + 1, j0 + 1] * fu * fv)

    def rasterise_density(self, cell_of_pixel: np.ndarray, per_cell_density: np.ndarray) -> np.ndarray:
        return per_cell_density[cell_of_pixel]


def project_to_disc(p: np.ndarray) -> np.ndarray:
    r = np.hypot(p[:, 0], p[:, 1])
    s = np.where(r > 1.0, 1.0 / np.maximum(r, 1e-12), 1.0)
    return p * s[:, None]


def tangential(v: np.ndarray, p: np.ndarray, h: float) -> np.ndarray:
    """Remove the radial component of the velocity near the rim (full at the rim, fading out over 3 pixels): the circle is a no-flux wall."""
    r = np.hypot(p[:, 0], p[:, 1])
    w = np.clip((r - (1 - 3 * h)) / (3 * h), 0.0, 1.0)
    n = p / np.maximum(r, 1e-12)[:, None]
    return v - (w * np.einsum("ij,ij->i", v, n))[:, None] * n


def equalise(disc: Disc, rho0: np.ndarray, points: np.ndarray, t_end: float = 0.6, dt0: float = 2e-5, growth: float = 1.06,
             dt_max: float = 4e-3, max_disp: float = 0.35) -> np.ndarray:
    """Gastner-Newman diffusion flow: advect `points` (k,2) by v = -grad(rho)/rho while rho diffuses (no-flux wall). Returns positions."""
    p = points.copy()
    rho = rho0.copy()
    t, dt = 0.0, dt0
    I = sp.identity(disc.N, format="csc")
    cache = {}
    while t < t_end - 1e-12:
        dt = min(dt, dt_max, t_end - t)
        key = round(dt, 12)
        lu = cache.get(key) or splu((I - dt * disc.Lap).tocsc())
        if dt >= dt_max - 1e-12:
            cache[key] = lu
        rho_new = lu.solve(rho)
        vx0, vy0 = disc.velocity_fields(rho)
        vx1, vy1 = disc.velocity_fields(rho_new)
        vmax = max(np.nanmax(np.abs(disc.sample(vx0, p))), np.nanmax(np.abs(disc.sample(vy0, p))), 1e-9)
        m = max(1, int(np.ceil(vmax * dt / (max_disp * disc.h))))
        for s in range(m):
            a0, a1 = s / m, (s + 1) / m
            am = 0.5 * (a0 + a1)
            ds = dt / m
            vx, vy = (1 - a0) * vx0 + a0 * vx1, (1 - a0) * vy0 + a0 * vy1
            k1 = tangential(np.stack([disc.sample(vx, p), disc.sample(vy, p)], 1), p, disc.h)
            pm = project_to_disc(p + 0.5 * ds * k1)
            vx, vy = (1 - am) * vx0 + am * vx1, (1 - am) * vy0 + am * vy1
            k2 = tangential(np.stack([disc.sample(vx, pm), disc.sample(vy, pm)], 1), pm, disc.h)
            p = project_to_disc(p + ds * k2)
        rho, t = rho_new, t + dt
        dt *= growth
    return p


def moser(disc: Disc, rho0: np.ndarray, points: np.ndarray, max_disp: float = 0.25, dt_max: float = 0.02) -> np.ndarray:
    """Moser's flow from density rho0 (node values, mean > 0) to the uniform density, no-flux boundary.

    With rho_t = (1-t) rho0 + t rho_bar the continuity equation d_t rho + div(rho v) = 0 needs div(rho_t v) = rho0 - rho_bar, so
    rho_t v = grad u with Laplace(u) = rho0 - rho_bar: ONE Poisson solve (Neumann), then v_t(x) = grad u(x) / rho_t(x).
    The flow is an exact diffeomorphism of a smooth positive density, so cells never tangle, and at t = 1 the pushed-forward
    density is uniform: every cell area becomes proportional to its mass.
    """
    rb = rho0.mean()
    f = rho0 - rb
    L = disc.Lap.tocsc()
    A = (L - 1e-9 * sp.identity(disc.N)).tocsc()
    u = splu(A).solve(f)
    ug = disc.to_grid(u)
    ux, uy = np.gradient(ug, disc.h, edge_order=1)
    rg = disc.to_grid(rho0)
    p = points.copy()
    t = 0.0

    def vel(p, t):
        r = (1 - t) * disc.sample(rg, p) + t * rb
        v = np.stack([disc.sample(ux, p), disc.sample(uy, p)], 1) / r[:, None]
        return tangential(v, p, disc.h)

    while t < 1.0 - 1e-12:
        v1 = vel(p, t)
        vmax = max(np.abs(v1).max(), 1e-9)
        dt = min(dt_max, max_disp * disc.h / vmax, 1.0 - t)
        k1 = v1
        k2 = vel(project_to_disc(p + 0.5 * dt * k1), t + 0.5 * dt)
        k3 = vel(project_to_disc(p + 0.5 * dt * k2), t + 0.5 * dt)
        k4 = vel(project_to_disc(p + dt * k3), t + dt)
        p = project_to_disc(p + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4))
        t += dt
    return p
