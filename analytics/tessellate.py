"""Equal-area tessellation of the unit disc (capacity-constrained power diagram + vertex-level area refinement)."""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg  # noqa: F401
from scipy.sparse.linalg import lsmr
from scipy.spatial import ConvexHull, cKDTree

NGON_COARSE = 96


def ngon(n: int) -> np.ndarray:
    a = 2 * np.pi * np.arange(n) / n
    return np.stack([np.cos(a), np.sin(a)], 1)


def poly_area(p: np.ndarray) -> float:
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def clip_halfplane(poly: list, n: np.ndarray, c: float) -> list:
    """Keep the part with n.x <= c (Sutherland-Hodgman, convex polygon in, convex out)."""
    out = []
    m = len(poly)
    for k in range(m):
        a, b = poly[k], poly[(k + 1) % m]
        da, db = n[0] * a[0] + n[1] * a[1] - c, n[0] * b[0] + n[1] * b[1] - c
        if da <= 0:
            out.append(a)
        if (da < 0 < db) or (db < 0 < da):
            t = da / (da - db)
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return out


def power_neighbours(sites: np.ndarray, w: np.ndarray) -> list:
    z = (sites**2).sum(1) - w
    if len(sites) <= 5:                                    # too few points for a 3-D hull: every pair is a neighbour
        return [set(range(len(sites))) - {i} for i in range(len(sites))]
    try:
        hull = ConvexHull(np.column_stack([sites, z]))
    except Exception:                                      # degenerate (collinear) input: jitter by far less than a pixel
        hull = ConvexHull(np.column_stack([sites + 1e-9 * np.random.default_rng(0).normal(size=sites.shape), z]))
    nb = [set() for _ in range(len(sites))]
    for simplex, eq in zip(hull.simplices, hull.equations):
        if eq[2] < 0:  # lower hull facets only (outward normal points down)
            for a in simplex:
                for b in simplex:
                    if a != b:
                        nb[a].add(int(b))
    return nb


def power_cells(sites: np.ndarray, w: np.ndarray, rim: np.ndarray) -> list:
    nb = power_neighbours(sites, w)
    m = len(rim)
    nrm = [(0.5 * (rim[k] + rim[(k + 1) % m]), rim[(k + 1) % m] - rim[k]) for k in range(m)]
    rn = [np.array([e[1], -e[0]]) for _, e in nrm]            # outward normals of the CCW rim polygon edges
    rc = [float(rn[k] @ rim[k]) for k in range(m)]
    box = [(-1.6, -1.6), (1.6, -1.6), (1.6, 1.6), (-1.6, 1.6)]
    cells = []
    for i, s in enumerate(sites):
        if not nb[i]:
            cells.append(np.zeros((0, 2)))
            continue
        poly = list(box)
        for j in nb[i]:
            d = sites[j] - s
            c = (sites[j] @ sites[j] - s @ s - w[j] + w[i]) / 2.0
            poly = clip_halfplane(poly, d, c)
            if len(poly) < 3:
                break
        if len(poly) >= 3 and max(p[0] ** 2 + p[1] ** 2 for p in poly) > 0.9 * 0.9:
            for k in range(m):
                poly = clip_halfplane(poly, rn[k], rc[k])
                if len(poly) < 3:
                    break
        cells.append(np.array(poly) if len(poly) >= 3 else np.zeros((0, 2)))
    return cells


def areas(cells) -> np.ndarray:
    return np.array([poly_area(c) if len(c) >= 3 else 0.0 for c in cells])


def centroid(c: np.ndarray) -> np.ndarray:
    x, y = c[:, 0], c[:, 1]
    cr = x * np.roll(y, -1) - np.roll(x, -1) * y
    a = cr.sum() / 2
    return np.array([((x + np.roll(x, -1)) * cr).sum(), ((y + np.roll(y, -1)) * cr).sum()]) / (6 * a)


def _laplacian_weights(sites, w, cells, nb):
    rows, cols, vals = [], [], []
    for i, c in enumerate(cells):
        if len(c) < 3:
            continue
        for j in nb[i]:
            d = sites[j] - sites[i]
            dn = np.hypot(*d)
            cc = (sites[j] @ sites[j] - sites[i] @ sites[i] - w[j] + w[i]) / 2.0
            dist = np.abs(c @ d - cc) / dn
            on = c[dist < 1e-9]
            if len(on) >= 2:
                L = np.hypot(*(on.max(0) - on.min(0))) if len(on) == 2 else max(np.hypot(*(p - q)) for p in on for q in on)
                rows.append(i); cols.append(j); vals.append(L / (2 * dn))
    return sp.csr_matrix((vals, (rows, cols)), shape=(len(sites), len(sites)))


def equal_area_power(sites: np.ndarray, target: np.ndarray, rim: np.ndarray, w0=None, iters: int = 12, tol: float = 0.01):
    """Newton on the semi-discrete transport dual: dA_i/dw_i = sum_j k_ij, dA_i/dw_j = -k_ij, k_ij = edge_length/(2 dist)."""
    w = np.zeros(len(sites)) if w0 is None else w0.copy()
    nb = power_neighbours(sites, w)
    cells = power_cells(sites, w, rim)
    a = areas(cells)
    for _ in range(iters):
        err = np.abs(a - target) / target
        if err.max() < tol:
            break
        W = _laplacian_weights(sites, w, cells, nb)
        W = (W + W.T) / 2
        K = sp.diags(np.asarray(W.sum(1)).ravel()) - W
        dw = sp.linalg.spsolve((K + 1e-9 * sp.identity(len(sites))).tocsc(), target - a)
        step = 1.0
        while step > 1e-3:
            wn = w + step * dw
            nbn = power_neighbours(sites, wn)
            cn = power_cells(sites, wn, rim)
            an = areas(cn)
            if (an > 0).all() and np.abs(an - target).max() < np.abs(a - target).max():
                w, nb, cells, a = wn, nbn, cn, an
                break
            step /= 2
        else:
            break
    return w, cells


def cvt_equal_area(sites: np.ndarray, rim: np.ndarray, outer: int = 14, alpha: float = 0.3):
    k = len(sites)
    target = np.full(k, poly_area(rim) / k)
    w = None
    for _ in range(outer):
        w, cells = equal_area_power(sites, target, rim, None, iters=8, tol=0.02)
        cen = np.array([centroid(c) if len(c) >= 3 else sites[i] for i, c in enumerate(cells)])
        sites = sites + alpha * (cen - sites)
    w, cells = equal_area_power(sites, target, rim, w, iters=15, tol=0.005)
    return sites, w, cells


def unify_vertices(cells: list, tol: float = 6e-3):
    """Merge coincident vertices across cells. Returns (verts (V,2), cell_vertex_ids list)."""
    allp = np.concatenate([c for c in cells if len(c)])
    tree = cKDTree(allp)
    pairs = tree.query_pairs(tol, output_type="ndarray")
    parent = np.arange(len(allp))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b in pairs:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    roots = np.array([find(i) for i in range(len(allp))])
    uniq, inv = np.unique(roots, return_inverse=True)
    verts = np.array([allp[roots == r].mean(0) for r in uniq])
    onrim = np.array([np.any(np.hypot(allp[roots == r][:, 0], allp[roots == r][:, 1]) > 1 - 2e-5) for r in uniq])
    verts[onrim] /= np.hypot(verts[onrim, 0], verts[onrim, 1])[:, None]
    ids, o = [], 0
    for c in cells:
        ids.append(inv[o:o + len(c)].tolist())
        o += len(c)
    return verts, ids


def dedupe_cell(ids: list) -> list:
    out = []
    for v in ids:
        if not out or out[-1] != v:
            out.append(v)
    if len(out) > 1 and out[0] == out[-1]:
        out.pop()
    return out


def cell_areas(V: np.ndarray, cells: list) -> np.ndarray:
    return np.array([poly_area(V[c]) for c in cells])


def area_jacobian(V: np.ndarray, cells: list) -> sp.csr_matrix:
    rows, cols, vals = [], [], []
    for i, c in enumerate(cells):
        P = V[c]
        nxt, prv = np.roll(P, -1, 0), np.roll(P, 1, 0)
        gx = 0.5 * (nxt[:, 1] - prv[:, 1])      # dA/dx_k
        gy = 0.5 * (prv[:, 0] - nxt[:, 0])      # dA/dy_k
        for k, v in enumerate(c):
            rows += [i, i]; cols += [2 * v, 2 * v + 1]; vals += [gx[k], gy[k]]
    return sp.csr_matrix((vals, (rows, cols)), shape=(len(cells), 2 * len(V)))


SPIKE_DEG = 12.0


def angles(P: np.ndarray) -> np.ndarray:
    a, b = np.roll(P, 1, 0) - P, np.roll(P, -1, 0) - P
    ang = np.degrees(np.arctan2(b[:, 0] * a[:, 1] - b[:, 1] * a[:, 0], (a * b).sum(1)))
    return np.where(ang < 0, ang + 360.0, ang)


def cell_ok(P: np.ndarray) -> bool:
    """Simple polygon with no spike: every interior angle lies in (SPIKE_DEG, 360 - SPIKE_DEG)."""
    from shapely.geometry import Polygon
    if not Polygon(P).is_valid:
        return False
    a, b = np.roll(P, 1, 0) - P, np.roll(P, -1, 0) - P
    ok = (np.hypot(a[:, 0], a[:, 1]) > 1e-9) & (np.hypot(b[:, 0], b[:, 1]) > 1e-9)      # coincident vertices (collapsed slivers) are allowed
    ang = np.degrees(np.arctan2(b[:, 0] * a[:, 1] - b[:, 1] * a[:, 0], (a * b).sum(1)))
    interior = np.where(ang < 0, ang + 360.0, ang)
    return bool((((interior > SPIKE_DEG) & (interior < 360.0 - SPIKE_DEG)) | ~ok).all())


def n_invalid(V: np.ndarray, cells: list) -> int:
    return sum(not cell_ok(V[c]) for c in cells)


def all_simple(V: np.ndarray, cells: list) -> bool:
    return n_invalid(V, cells) == 0


def refine_areas(V0: np.ndarray, cells: list, target: np.ndarray, rim_ids: np.ndarray, floor: float, iters: int = 40, mu0: float = 1e-3,
                 verbose=False, simple=False, smooth: float = 0.0, freeze: bool = False):
    """Levenberg-Marquardt on vertex positions so cell areas hit `target` (relative residuals, floored).

    Rim vertices stay on the circle. `smooth` adds a Laplacian regulariser (interior vertex minus the mean of its neighbours) that keeps
    cells well shaped; `simple` accepts only steps that leave no more invalid (self-intersecting) cells than the start had.
    Returns (V, area residuals)."""
    V = V0.copy()
    nv = len(V)
    scale = np.maximum(target, floor)
    resid = lambda V: (cell_areas(V, cells) - target) / scale  # noqa: E731
    n_bad0 = n_invalid(V, cells) if simple else 0
    rim_ids = np.asarray(rim_ids)
    if smooth > 0:
        nbrs = [set() for _ in range(nv)]
        for c in cells:
            for a_, b_ in zip(c, c[1:] + c[:1]):
                nbrs[a_].add(b_); nbrs[b_].add(a_)
        interior = np.ones(nv, bool); interior[rim_ids] = False
        rr, cc, vv = [], [], []
        for v in range(nv):
            if interior[v]:
                rr.append(v); cc.append(v); vv.append(1.0)
                for u in nbrs[v]:
                    rr.append(v); cc.append(u); vv.append(-1.0 / len(nbrs[v]))
        Lm2 = sp.kron(sp.csr_matrix((vv, (rr, cc)), shape=(nv, nv)), sp.identity(2), format="csr") * smooth
    def full(V, r):
        parts = [r, 50.0 * (np.hypot(V[rim_ids, 0], V[rim_ids, 1]) - 1.0)]
        if smooth > 0:
            parts.append(Lm2 @ V.ravel())
        return np.concatenate(parts)
    r = resid(V)
    F = full(V, r)
    mu = mu0
    ri2 = np.stack([2 * rim_ids, 2 * rim_ids + 1], 1).ravel()
    for it in range(iters):
        J = sp.diags(1.0 / scale) @ area_jacobian(V, cells)
        rad = V[rim_ids] / np.hypot(V[rim_ids, 0], V[rim_ids, 1])[:, None]
        pen = sp.csr_matrix((50.0 * rad.ravel(), (np.repeat(np.arange(len(rim_ids)), 2), ri2)), shape=(len(rim_ids), 2 * nv))
        blocks = [J, pen] + ([Lm2] if smooth > 0 else [])
        dx = lsmr(sp.vstack(blocks).tocsr(), -F, damp=np.sqrt(mu), atol=1e-12, btol=1e-12, maxiter=3000)[0].reshape(-1, 2)
        le = np.full(nv, np.inf)                       # trust region: a vertex moves at most a third of its shortest incident edge
        for c in cells:
            P = V[c]
            e = np.hypot(*(np.roll(P, -1, 0) - P).T)
            np.minimum.at(le, c, np.minimum(e, np.roll(e, 1)))
        le = np.maximum(le, 1e-4)                      # collapsed slivers have zero-length edges: keep their vertices movable
        dx = dx / np.maximum(np.hypot(dx[:, 0], dx[:, 1]) / (0.33 * le), 1.0)[:, None]
        if simple and freeze:          # freeze the vertices of any cell the full step would break so one awkward cell cannot veto the step
            for _rep in range(10):
                Vt = V + dx
                Vt[rim_ids] /= np.hypot(Vt[rim_ids, 0], Vt[rim_ids, 1])[:, None]
                bad_ids = [i for i, c in enumerate(cells) if not cell_ok(Vt[c])]
                if len(bad_ids) <= n_bad0:
                    break
                dx[list({v for i in bad_ids for v in cells[i]})] = 0.0
        ok, alpha = False, 1.0
        for _ in range(8):
            Vn = V + alpha * dx
            Vn[rim_ids] /= np.hypot(Vn[rim_ids, 0], Vn[rim_ids, 1])[:, None]
            if (cell_areas(Vn, cells) > 0).all() and (not simple or n_invalid(Vn, cells) <= n_bad0):
                rn = resid(Vn)
                Fn = full(Vn, rn)
                if (Fn**2).sum() < (F**2).sum():
                    ok = True
                    break
            alpha /= 2
        if not ok:
            mu *= 4
            if mu > 1e4:
                break
            continue
        V, r, F = Vn, rn, Fn
        mu = max(mu / (3 if alpha == 1.0 else 1), 1e-6)
        if simple:
            n_bad0 = min(n_bad0, n_invalid(V, cells))
        if verbose:
            print(it, alpha, float(np.abs(r).max()), float((F**2).sum()), mu)
        if np.abs(r[target >= floor]).max() < 1e-4 and smooth == 0:
            break
    return V, r


def collapse_loops(V: np.ndarray, cells: list, rim_ids: np.ndarray, rounds: int = 12, max_rel_area: float = 0.05) -> np.ndarray:
    """Repair tiny self-intersection loops (a sliver tip that crossed its opposite edge): collapse the vertices of each loop onto the
    loop's centroid. A loop larger than max_rel_area of its cell is left alone (and reported by n_invalid)."""
    from shapely.geometry import MultiPolygon, Point, Polygon
    from shapely.validation import make_valid
    V = V.copy()
    rim = set(np.asarray(rim_ids).tolist())
    for _ in range(rounds):
        changed = False
        for c in cells:
            P = Polygon(V[c])
            if P.is_valid:
                continue
            mv = make_valid(P)
            parts = list(mv.geoms) if hasattr(mv, "geoms") else [mv]
            parts = [g for g in parts if g.geom_type == "Polygon"]
            if len(parts) < 2:
                continue
            parts.sort(key=lambda g: g.area)
            tot = sum(g.area for g in parts)
            for loop in parts[:-1]:
                if loop.area > max_rel_area * tot:
                    continue
                ctr = loop.centroid
                r = np.sqrt(loop.area / np.pi) + 1e-9
                for v in c:
                    if v not in rim and Point(V[v]).distance(loop) < 2 * r + 1e-6:
                        V[v] = (ctr.x, ctr.y)
                        changed = True
        if not changed:
            break
    return V


def subdivide_edges(V: np.ndarray, cells: list, rim_ids: np.ndarray, k: int = 2):
    """Insert k - 1 points on every interior edge (shared by both cells) so edges can bend. Rim edges are left alone."""
    rim = set(np.asarray(rim_ids).tolist())
    new_pts, mid = [], {}
    nv = len(V)
    count = {}
    for c in cells:
        for a, b in zip(c, c[1:] + c[:1]):
            count[(min(a, b), max(a, b))] = count.get((min(a, b), max(a, b)), 0) + 1
    for (a, b), n in sorted(count.items()):
        if n == 2 and not (a in rim and b in rim):
            ids = []
            for j in range(1, k):
                t = j / k
                new_pts.append((1 - t) * V[a] + t * V[b])
                ids.append(nv + len(new_pts) - 1)
            mid[(a, b)] = ids
    out = []
    for c in cells:
        nc = []
        for a, b in zip(c, c[1:] + c[:1]):
            nc.append(a)
            key = (min(a, b), max(a, b))
            if key in mid:
                ids = mid[key] if a < b else mid[key][::-1]
                nc.extend(ids)
        out.append(nc)
    return np.vstack([V, np.array(new_pts)]) if new_pts else V, out
