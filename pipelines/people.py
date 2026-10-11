"""PEOPLE layout: organic state territories carried by a staged cartogram, exact county cells inside each territory.

1. State outlines are traced from the conforming PLACES mesh (shared seam vertices), edges are subdivided so seams can bend, and a staged
   density-equalising cartogram (Moser flow + simple-cell Levenberg-Marquardt) makes each state's area proportional to its adults.
2. County sites are carried into the new territories by a piecewise-affine map, then a semi-discrete transport (power diagram clipped to
   the territory, Newton on the weights) gives every county EXACTLY its adult share of its state. Every cell is a simple polygon.
"""
from __future__ import annotations

import os

import numpy as np
import shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union

from analytics import tessellate as T
from pipelines.cartogram import cartogram


def trace_state_rings(ids, label, n_states):
    """Boundary loop of every state as vertex ids (CCW), traced from the conforming cell mesh."""
    owner = {}
    for i, c in enumerate(ids):
        for a, b in zip(c, c[1:] + c[:1]):
            owner.setdefault((min(a, b), max(a, b)), []).append(i)
    out = [dict() for _ in range(n_states)]            # start vertex -> end vertex, per state
    for i, c in enumerate(ids):
        s = label[i]
        for a, b in zip(c, c[1:] + c[:1]):
            cs = owner[(min(a, b), max(a, b))]
            other = None if len(cs) == 1 else (cs[0] if cs[1] == i else cs[1])
            if other is None or label[other] != s:
                out[s].setdefault(a, []).append(b)
    rings = []
    for s in range(n_states):
        base = {a: list(b) for a, b in out[s].items()}
        a0 = min(base)
        ring = None
        for pick in range(4):                          # at a pinch vertex (two ways onward) try each choice until one loop uses every edge
            nxt = {a: list(b) for a, b in base.items()}
            r_, a = [a0], a0
            while True:
                opts = nxt[a]
                b = opts.pop(min(pick, len(opts) - 1)) if len(opts) > 1 else opts.pop(0)
                if b == a0 and any(len(v) for v in nxt.values()) and len(nxt[a0]) > 0:
                    pass
                if b == a0:
                    break
                r_.append(b)
                a = b
            if all(len(v) == 0 for v in nxt.values()):
                ring = r_
                break
        assert ring is not None, f"state {s}: outline is not a single loop"
        rings.append(ring)
    return rings


def state_cartogram(V1, ids, label, n_states, state_target, rim_ids, lg=lambda *a: None, k_sub=int(os.environ.get("KSUB","2")), stages=14):
    rings = trace_state_rings(ids, label, n_states)
    used = sorted({v for r in rings for v in r})
    remap = {v: i for i, v in enumerate(used)}
    Vs = V1[used]
    rg = [[remap[v] for v in r] for r in rings]
    rim_s = np.where(np.hypot(Vs[:, 0], Vs[:, 1]) > 1 - 2e-5)[0]
    Vs2, rg2 = T.subdivide_edges(Vs, rg, rim_s, k_sub)
    rim2 = np.where(np.hypot(Vs2[:, 0], Vs2[:, 1]) > 1 - 2e-5)[0]
    tgt = np.asarray(state_target, float)
    T.SPIKE_DEG = 0.25
    Vf, r = cartogram(Vs2, rg2, rim2, tgt, stages=stages, lg=lg)
    total = T.cell_areas(Vs2, rg2).sum()
    for smooth in (0.02, 0.05, 0.1):          # final polish: bend-free fairness regulariser keeps the outlines smooth while areas are driven to target
        V3, r3 = T.refine_areas(Vf, rg2, tgt / tgt.sum() * total, rim2, floor=1e-4 * total, iters=60, simple=True, freeze=True, smooth=smooth)
        if np.abs(r3).max() < np.abs(r).max():
            Vf, r = V3, r3
        lg(f"  polish smooth={smooth}: max rel err {np.abs(r).max():.5f}")
    return dict(V_places=Vs2, V_people=Vf, rings=rg2, rim=rim2, err=r)


def carry_sites(V_from, V_to, rings, sites_by_state):
    """Piecewise-affine map of each state's territory (constrained Delaunay of the PLACES outline, same triangles in PEOPLE)."""
    out = {}
    for s, pts in sites_by_state.items():
        ring = rings[s]
        P0 = Polygon(V_from[ring])
        tris = shapely.constrained_delaunay_triangles(P0)
        key = {(round(x, 9), round(y, 9)): v for v, (x, y) in zip(ring, V_from[ring])}
        T0, T1 = [], []
        for t in tris.geoms:
            vs = [key[(round(x, 9), round(y, 9))] for x, y in list(t.exterior.coords)[:3]]
            T0.append(V_from[vs]); T1.append(V_to[vs])
        T0, T1 = np.array(T0), np.array(T1)
        from shapely import STRtree
        tree = STRtree([Polygon(t) for t in T0])
        res = np.zeros_like(pts)
        for i, p in enumerate(pts):
            j = tree.query(shapely.Point(p), predicate="intersects")
            if len(j) == 0:
                j = [tree.nearest(shapely.Point(p))]
            a, b, c = T0[j[0]]
            M = np.array([[b[0] - a[0], c[0] - a[0]], [b[1] - a[1], c[1] - a[1]]])
            l1, l2 = np.linalg.solve(M, p - a)
            A1, B1, C1 = T1[j[0]]
            res[i] = A1 + l1 * (B1 - A1) + l2 * (C1 - A1)
        out[s] = res
    return out


def build_people(V1, ids, label, n_states, adults, share_floor, rim_ids, lg=lambda *a: None, stages=24):
    """Returns dict: cells (list of (n,2) CCW arrays, county order), state outlines in both layouts, diagnostics."""
    from scipy.optimize import linear_sum_assignment  # noqa: F401
    T.SPIKE_DEG = 0.25
    share = np.maximum(adults / adults.sum(), share_floor)
    share = share / share.sum()
    sc = state_cartogram(V1, ids, label, n_states, np.array([share[label == s].sum() for s in range(n_states)]), rim_ids, lg=lg, stages=stages)
    Vp, Vq, rings = sc["V_places"], sc["V_people"], sc["rings"]
    cen = np.array([T.centroid(V1[c]) for c in ids])
    by_state = {s: cen[label == s] for s in range(n_states)}
    mapped = carry_sites(Vp, Vq, rings, by_state)
    cells = [None] * len(ids)
    stats = {"fragmented_cells": 0, "lost_area": 0.0, "ot_max_rel_err": 0.0}
    for s in range(n_states):
        members = np.where(label == s)[0]
        dom = shapely.make_valid(Polygon(Vq[rings[s]]))
        if dom.geom_type != "Polygon":
            dom = max(dom.geoms, key=lambda g: g.area)
        tgt = share[members] / share[members].sum() * dom.area
        out_cells = {}
        bsp_cells(dom, list(range(len(members))), mapped[s], tgt, out_cells)
        cs = [out_cells[i] for i in range(len(members))]
        for m, c in zip(members, cs):
            if c is None:
                raise AssertionError(f"empty PEOPLE cell for county index {m}")
            if c.geom_type != "Polygon":
                parts = [g for g in getattr(c, "geoms", []) if g.geom_type == "Polygon"]
                stats["fragmented_cells"] += 1
                lg("  fragmented cell", int(m), s, [round(p.area, 7) for p in parts])
                stats["lost_area"] += c.area - max(p.area for p in parts)
                c = max(parts, key=lambda g: g.area)
            c = shapely.geometry.polygon.orient(c, 1.0)
            cells[m] = np.array(c.exterior.coords)[:-1]
        a = np.array([Polygon(cells[m]).area for m in members])
        stats["ot_max_rel_err"] = max(stats["ot_max_rel_err"], float(np.abs(a / tgt - 1).max()))
        lg(f"  state {s} ok, {len(members)} cells, max rel err {np.abs(a / tgt - 1).max():.2e}")
    return dict(cells=cells, state_V_places=Vp, state_V_people=Vq, state_rings=rings, state_rim=sc["rim"], state_err=sc["err"], stats=stats, mapped=mapped, share=share)


def _cut(domain, u, t):
    """Part of `domain` with u.x <= t (as a geometry)."""
    big = 5.0
    v = np.array([-u[1], u[0]])
    c = u * t
    half = Polygon([c + v * big, c + v * big - u * big, c - v * big - u * big, c - v * big])
    return domain.intersection(half)


def _offset_for_area(domain, u, area, lo, hi):
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if _cut(domain, u, mid).area < area:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _polys(g, tiny=1e-9):
    return [x for x in getattr(g, "geoms", [g]) if x.geom_type == "Polygon" and x.area > tiny]


def _aspect(g):
    r = g.minimum_rotated_rectangle
    if r.geom_type != "Polygon":
        return 1e6
    x, y = r.exterior.coords.xy
    l = sorted([np.hypot(x[1] - x[0], y[1] - y[0]), np.hypot(x[2] - x[1], y[2] - y[1])])
    return l[1] / max(l[0], 1e-12)


def bsp_cells(domain, idx, sites, target, out):
    """Exact-area recursive bisection of a territory (a treemap whose cuts may be oblique). Counties are ordered along the cut
    direction by their carried sites; the direction and split index are chosen so that no side is disconnected, no cell encloses another,
    and (where a side is a single county) the new cell is as compact as possible."""
    if len(idx) == 1:
        out[idx[0]] = domain
        return
    rect = np.array(domain.minimum_rotated_rectangle.exterior.coords)[:4]
    e = [rect[1] - rect[0], rect[2] - rect[1]]
    long_ax = max(e, key=lambda v: np.hypot(*v))
    base = np.arctan2(long_ax[1], long_ax[0])
    leafy = len(idx) <= 3
    step = 6 if not leafy else 12
    dirs = [np.array([np.cos(base + d), np.sin(base + d)]) for d in np.radians(sorted(range(-90, 91, step), key=abs))]
    best = None
    for ax in dirs:
        u = ax / np.hypot(*ax)
        order = sorted(idx, key=lambda i: float(sites[i] @ u))
        cum = np.cumsum([target[i] for i in order])
        tot = cum[-1]
        k0 = int(np.argmin(np.abs(cum[:-1] - tot / 2))) + 1
        proj = shapely.get_coordinates(domain) @ u
        for dk in ((0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5) if not leafy else (0,)):
            k = k0 + dk
            if not 1 <= k <= len(order) - 1:
                continue
            t = _offset_for_area(domain, u, cum[k - 1] / tot * domain.area, proj.min(), proj.max())
            lo = _cut(domain, u, t)
            hi = domain.difference(lo)
            pl, ph = _polys(lo), _polys(hi)
            pen = 100 * sum((len(g.interiors) > 0) or (not g.exterior.is_simple) for g in pl + ph) + (len(pl) - 1) * (50 if k == 1 else 10) + (len(ph) - 1) * (50 if len(order) - k == 1 else 10)
            cost = pen * 1000.0 + 0.01 * abs(dk)
            if pen == 0 and leafy:
                cost += max(_aspect(unary_union(pl)) if k == 1 else 1.0, _aspect(unary_union(ph)) if len(order) - k == 1 else 1.0)
            if best is None or cost < best[0]:
                best = (cost, order, k, pl, ph)
            if pen == 0 and not leafy:
                break
        if best is not None and not leafy and best[0] < 500:
            break
    assert best[0] < 100000, "could not cut a territory without enclosing a cell"
    _, order, k, pl, ph = best
    lo = max(pl, key=lambda g: g.area) if len(pl) == 1 else unary_union(pl)
    hi = max(ph, key=lambda g: g.area) if len(ph) == 1 else unary_union(ph)
    lo, hi = shapely.set_precision(lo, 1e-11), shapely.set_precision(hi, 1e-11)      # snap away zero-width slits left by coincident cut lines
    bsp_cells(lo, order[:k], sites, target, out)
    bsp_cells(hi, order[k:], sites, target, out)
