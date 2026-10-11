"""DR-1: exact offline disc layouts (PLACES equal area, PEOPLE adult-weighted) with shared topology.

Pipeline: Albers seeds -> density-equalising flow (seeds spread uniformly over the disc) -> capacity-constrained power diagram
(exact transport weights, light Lloyd relaxation) -> vertex-level least-squares area refinement -> PEOPLE: the SAME vertices
carried by a no-flux Gastner-Newman diffusion flow, then refined to the adult-share areas. Deterministic; cached in data/interim.
"""
from __future__ import annotations

import hashlib
import json
import os
import pickle
import time

import numpy as np
import polars as pl
import shapely
from scipy.ndimage import gaussian_filter
from shapely.geometry import Polygon

from analytics import tessellate as T
from analytics.albers import positions
from analytics.flow import Disc, equalise
from pipelines.common import INTERIM, RAW

NRIM = 720            # rim polygon vertices (sagitta 1.9e-6 of the radius)
FLOOR_SHARE = 1e-5    # PEOPLE target floor (share of the disc): counties with fewer adults than this share are drawn at the floor
KEY_SHARE = 1e-5      # cells at least this share of the disc are held to the area tolerance
Q = 32767
PASSES = int(os.environ.get("LAYOUT_PASSES", "3"))
GRID = int(os.environ.get("LAYOUT_GRID", "256"))
LLOYD = int(os.environ.get("LAYOUT_LLOYD", "40"))   # capacity-constrained Lloyd steps (regular cells have no short edges)
SMOOTH = float(os.environ.get("LAYOUT_SMOOTH", "0.0"))   # Laplacian regulariser weight in the PEOPLE refinements


def _seeds(lon, lat, state, n=256):
    xy = positions(lon, lat, state)
    q = xy - np.median(xy, 0)
    q = q / np.percentile(np.hypot(q[:, 0], q[:, 1]), 99.5) * 0.93
    disc = Disc(n)
    H, _, _ = np.histogram2d(q[:, 0], q[:, 1], bins=n, range=[[-1, 1], [-1, 1]])
    rho = gaussian_filter(H, 2.5)[disc.mask]
    rho = rho / rho.mean() * 0.85 + 0.15
    return equalise(disc, rho, q, t_end=0.6, growth=1.12, dt_max=8e-3)


def _power_layout(seeds, k):
    rim_c, rim = T.ngon(T.NGON_COARSE), T.ngon(NRIM)
    tgt = np.full(k, T.poly_area(rim_c) / k)
    S = seeds.copy()
    for _ in range(LLOYD):
        w, cells = T.equal_area_power(S, tgt, rim_c, None, iters=10, tol=0.02)
        cen = np.array([T.centroid(c) for c in cells])
        S = S + 0.5 * (cen - S)
    tgt = np.full(k, T.poly_area(rim) / k)
    w, cells = T.equal_area_power(S, tgt, rim, None, iters=25, tol=1e-3)
    return S, w, cells


def _topology(cells):
    V, ids = T.unify_vertices(cells)
    ids = [T.dedupe_cell(c) for c in ids]
    return V, ids


def _edges(ids):
    cnt = {}
    for i, c in enumerate(ids):
        for a, b in zip(c, c[1:] + c[:1]):
            cnt.setdefault((min(a, b), max(a, b)), []).append(i)
    return cnt


def _fan_valid(V, tris):
    a = V[tris]
    return (np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]) > 0).all()


def build(counties: dict, verbose=False) -> dict:
    t0 = time.time()
    k = len(counties["fips"])
    lg = (lambda *a: print(f"[layout {time.time() - t0:5.0f}s]", *a, flush=True)) if verbose else (lambda *a: None)
    cp = INTERIM / "pd_cache.pkl"
    if cp.exists() and os.environ.get("LAYOUT_CACHE"):
        sites, w, cells = pickle.loads(cp.read_bytes())
    else:
        seeds = _seeds(counties["lon"], counties["lat"], counties["state"])
        lg("seeds")
        sites, w, cells = _power_layout(seeds, k)
        INTERIM.mkdir(parents=True, exist_ok=True)
        cp.write_bytes(pickle.dumps((sites, w, cells)))
    lg("power diagram")
    V0, ids = _topology(cells)
    cnt = _edges(ids)
    assert not [e for e, c in cnt.items() if len(c) > 2], "an edge is shared by more than 2 cells"
    r = np.hypot(V0[:, 0], V0[:, 1])
    rim_ids = np.where(r > 1 - 2e-5)[0]
    assert all(set(e) <= set(rim_ids.tolist()) for e, c in cnt.items() if len(c) == 1), "an unshared edge off the rim (T-junction)"
    # --- state contiguity: equal-area cells are interchangeable, so relabel counties to cells
    from scipy.optimize import linear_sum_assignment
    adj = cell_adjacency(ids)
    sts = sorted(set(counties["state"]))
    lab0 = np.array([sts.index(x) for x in counties["state"]])
    lab, moves = repair_contiguity_full(lab0, adj, ids)
    cen = np.array([V0[c].mean(0) for c in ids])
    perm = np.zeros(k, dtype=int)                       # county -> cell
    for si in range(len(sts)):
        cj, cc = np.where(lab0 == si)[0], np.where(lab == si)[0]
        D = np.hypot(*(sites[cj][:, None, :] - cen[cc][None, :, :]).transpose(2, 0, 1))
        ri, ci = linear_sum_assignment(D)
        perm[cj[ri]] = cc[ci]
    ids = [ids[perm[j]] for j in range(k)]
    lg("contiguity repaired", moves, "slides;", int((perm != np.arange(k)).sum()), "counties moved")
    area_disc = T.poly_area(T.ngon(NRIM))
    tgt_places = np.full(k, area_disc / k)
    V1, res = T.refine_areas(V0, ids, tgt_places, rim_ids, floor=tgt_places[0], iters=60, simple=True)
    lg("places refined", float(np.abs(res).max()))
    adults = np.array(counties["pop18_places"], float)
    from pipelines import people
    pe = people.build_people(V1, ids, lab0, len(sts), adults, FLOOR_SHARE, rim_ids, lg=lg)
    lg("people layout built", pe["stats"])
    share = pe["share"]
    return dict(places_cells=[V1[c] for c in ids], people_cells=pe["cells"], V_places=V1, ids=ids, rim_ids=rim_ids, share=share, share_pure=adults / adults.sum(),
                tgt_places=np.full(k, 1.0 / k), contiguity_slides=moves, counties_moved=int((perm != np.arange(k)).sum()), states=sts, label=lab0,
                state_V_places=pe["state_V_places"], state_V_people=pe["state_V_people"], state_rings=pe["state_rings"], state_err=pe["state_err"], people_stats=pe["stats"])


def cell_adjacency(ids):
    adj = [set() for _ in ids]
    for e, cs in _edges(ids).items():
        if len(cs) == 2:
            adj[cs[0]].add(cs[1]); adj[cs[1]].add(cs[0])
    return adj


def _components(cells_of_state, adj):
    mem, seen, comps = set(cells_of_state), set(), []
    for m in sorted(mem):
        if m in seen:
            continue
        comp, stack = [], [m]
        seen.add(m)
        while stack:
            x = stack.pop(); comp.append(x)
            for y in adj[x]:
                if y in mem and y not in seen:
                    seen.add(y); stack.append(y)
        comps.append(comp)
    return comps


def _phi(comps, adj):
    """Fragment cost: cells outside the largest component, weighted by 1 + graph distance to it."""
    cs = sorted(comps, key=len, reverse=True)
    if len(cs) == 1:
        return 0.0
    dist, frontier = {x: 0 for x in cs[0]}, list(cs[0])
    need = set().union(*map(set, cs[1:]))
    d = 0
    while frontier and need:
        d += 1
        nxt = []
        for x in frontier:
            for y in adj[x]:
                if y not in dist:
                    dist[y] = d; nxt.append(y); need.discard(y)
        frontier = nxt
    return float(sum(len(c) * (1 + min(dist.get(x, 99) for x in c)) for c in cs[1:]))


def repair_contiguity(label, adj, max_rounds=600, tries=600, seed=7, anneal=False):
    """label[cell] = state index. Equal-area cells are interchangeable, so slide county labels along cell paths until each state is
    one connected territory (accept a slide only if the total number of extra components drops). Returns (label, moves)."""
    rng = np.random.default_rng(seed)
    label = label.copy()
    n_states = label.max() + 1
    def comps_of(sts):
        return {s: _components(np.where(label == s)[0].tolist(), adj) for s in sts}
    allc = comps_of(range(n_states))
    moves = 0
    for _ in range(max_rounds):
        frag = [(len(c), s, k) for s, cs in allc.items() for k, c in enumerate(sorted(cs, key=len, reverse=True)) if k > 0]
        if not frag:
            break
        frag.sort()
        progressed = False
        for _, s, k in frag:
            cs = sorted(allc[s], key=len, reverse=True)
            main, comp = set(cs[0]), cs[k]
            # BFS over cells from the fragment to the main territory
            attempts = [(st, a) for a in range(tries) for st in comp]
            for start, att in attempts:
                prev, queue, goal = {start: None}, [start], None
                while queue and goal is None:
                    nxt = []
                    for x in queue:
                        order = sorted(adj[x]) if att == 0 else rng.permutation(sorted(adj[x])).tolist()
                        for y in order:
                            if y in prev:
                                continue
                            prev[y] = x
                            if y in main:
                                goal = x
                                break
                            nxt.append(y)
                        if goal is not None:
                            break
                    queue = nxt
                if goal is None:
                    continue
                path = []
                x = goal
                while x is not None:
                    path.append(x); x = prev[x]
                path = path[::-1]                       # start ... goal (goal adjacent to main)
                if len(path) < 2:
                    continue
                new = label.copy()
                for a, b in zip(path[:-1], path[1:]):   # slide: each cell takes the label of the next cell toward the goal
                    new[a] = label[b]
                new[path[-1]] = label[start]
                touched = {int(label[x]) for x in path}
                before = sum(_phi(allc[t], adj) for t in touched)
                old = label; label = new
                nc = comps_of(touched)
                after = sum(_phi(c, adj) for c in nc.values())
                if after < before or (anneal and after <= before + 6.0 and rng.random() < 0.5):
                    allc.update(nc); moves += 1; progressed = True
                    break
                label = old
            if progressed:
                break
        if not progressed:
            break
    return label, moves


def count_holes(ids, lab):
    """Number of extra boundary loops over all states (a state that encloses another has an inner loop)."""
    owner = {}
    for i, c in enumerate(ids):
        for a, b in zip(c, c[1:] + c[:1]):
            owner.setdefault((min(a, b), max(a, b)), []).append(i)
    out = {}
    for i, c in enumerate(ids):
        for a, b in zip(c, c[1:] + c[:1]):
            cs = owner[(min(a, b), max(a, b))]
            other = None if len(cs) == 1 else (cs[0] if cs[1] == i else cs[1])
            if other is None or lab[other] != lab[i]:
                out.setdefault(int(lab[i]), {}).setdefault(a, []).append(b)
    holes = 0
    for s, nxt in out.items():
        left = {a: list(v) for a, v in nxt.items()}
        loops = 0
        for a0 in sorted(left):
            while left[a0]:
                a = a0
                while True:
                    b = left[a].pop(0)
                    if b == a0:
                        break
                    a = b
                loops += 1
        holes += max(0, loops - 1)
    return holes


def repair_contiguity_full(label, adj, ids=None):
    best, bf, moves_tot = None, None, 0
    sts = range(label.max() + 1)
    frag = lambda L: sum(len(_components(np.where(L == t)[0].tolist(), adj)) - 1 for t in sts)  # noqa: E731
    for attempt in range(30):
        lab, moves = repair_contiguity(label, adj, seed=7 + attempt, anneal=attempt % 3 == 2)
        cur, cf = lab, frag(lab)
        for r in range(40 if attempt == 0 else 12):
            if cf == 0:
                break
            cand, _ = repair_contiguity(cur, adj, max_rounds=60, tries=60, seed=100 + r + 31 * attempt, anneal=True)
            cand, _ = repair_contiguity(cand, adj)
            f = frag(cand)
            if f < cf:
                cur, cf = cand, f
        h = count_holes(ids, cur) if ids is not None else 0
        score = (cf + h, cf)
        if best is None or score < bf:
            best, bf, moves_tot = cur, score, moves
        if bf[0] == 0:
            break
    return best, moves_tot


def _owner(P, V, ids):
    """Cell index containing each point (point-in-polygon via STRtree on the PLACES cells)."""
    polys = [Polygon(V[c]) for c in ids]
    tree = shapely.STRtree(polys)
    pts = shapely.points(P)
    hit = tree.query(pts, predicate="within")
    owner = -np.ones(len(P), dtype=int)
    owner[hit[0]] = hit[1]
    if (owner < 0).any():   # points on seams or the rim: nearest cell
        miss = np.where(owner < 0)[0]
        owner[miss] = tree.nearest(pts[miss])
    return owner
