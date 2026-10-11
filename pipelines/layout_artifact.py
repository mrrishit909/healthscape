"""DR-1 serialisation: two exact tessellations of the unit disc (PLACES, PEOPLE), quantised to int16, with triangles, neighbours,
seam classes, label points, state outlines that correspond vertex for vertex across the layouts, and area-error metrics."""
from __future__ import annotations

import numpy as np
import polars as pl
import shapely
from shapely import STRtree
from shapely.geometry import Point, Polygon
from shapely.ops import polylabel, unary_union

from analytics import tessellate as T
from pipelines.common import RAW
from pipelines.layout import FLOOR_SHARE, NRIM, Q

REGIONS = {"1": "Northeast", "2": "Midwest", "3": "South", "4": "West"}   # Census PEP REGION codes
SEAM = {0: "county seam (same state)", 1: "state seam", 2: "rim"}
DT = {"int16": "<i2", "uint16": "<u2", "uint8": "u1"}


def morton(q: np.ndarray) -> np.ndarray:
    x, y = (q[:, 0] + Q).astype(np.uint32), (q[:, 1] + Q).astype(np.uint32)
    def spread(v):
        v = (v | (v << 8)) & 0x00FF00FF
        v = (v | (v << 4)) & 0x0F0F0F0F
        v = (v | (v << 2)) & 0x33333333
        return (v | (v << 1)) & 0x55555555
    return spread(x) | (spread(y) << 1)


def delta16(a: np.ndarray) -> np.ndarray:
    return np.diff(a.astype(np.int32), prepend=0).astype(np.int64).astype(np.uint16).view(np.int16)


def undelta16(d: np.ndarray) -> np.ndarray:
    c = np.cumsum(d.astype(np.int32))
    return (((c + 32768) % 65536) - 32768).astype(np.int16)


def _det(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def _components(cells, nbr):
    mem, seen, comps = set(cells), set(), []
    for m in cells:
        if m in seen:
            continue
        comp, stack = [], [m]; seen.add(m)
        while stack:
            x = stack.pop(); comp.append(x)
            for y in nbr[x]:
                if y in mem and y not in seen:
                    seen.add(y); stack.append(y)
        comps.append(comp)
    return comps


def pack(cells: list, cst: np.ndarray) -> dict:
    """Quantise a list of CCW polygons, share identical vertices, triangulate, find neighbours and seam classes."""
    k = len(cells)
    rings, repaired = [], []
    for P in cells:
        q = np.round(np.asarray(P) * Q).astype(np.int32)
        keep = [0]
        for i in range(1, len(q)):
            if (q[i] != q[keep[-1]]).any():
                keep.append(i)
        if (q[keep[0]] == q[keep[-1]]).all() and len(keep) > 1:
            keep.pop()
        q = q[keep]
        pg = Polygon(q.astype(float) / Q)
        if not pg.is_valid:                              # a sliver that the int16 grid folded: keep its largest simple part
            g = shapely.make_valid(pg)
            part = max(getattr(g, "geoms", [g]), key=lambda x: x.area if x.geom_type == "Polygon" else 0)
            q = np.round(np.array(shapely.geometry.polygon.orient(part, 1.0).exterior.coords)[:-1] * Q).astype(np.int32)
            repaired.append(len(rings))
        rings.append(q)
    allq = np.concatenate(rings)
    uniq, inv = np.unique(allq, axis=0, return_inverse=True)
    order = np.argsort(morton(uniq), kind="stable")
    rank = np.empty(len(order), dtype=np.int64); rank[order] = np.arange(len(order))
    verts = uniq[order]
    ids, o = [], 0
    for r in rings:
        ids.append([int(rank[inv[o + j]]) for j in range(len(r))]); o += len(r)
    V = verts.astype(float) / Q
    polys = [Polygon(V[c]) for c in ids]
    assert all(p.is_valid and p.area > 0 for p in polys), "a cell is not a simple polygon after quantisation"
    # triangulation (constrained Delaunay, no Steiner points), stored as indices LOCAL to each cell's vertex list
    key = {(int(x), int(y)): i for i, (x, y) in enumerate(verts)}
    tri_local, tri_n, tri_glob = [], [], []
    for c, p in zip(ids, polys):
        loc = {v: j for j, v in reversed(list(enumerate(c)))}           # first occurrence wins if a vertex repeats
        if len(c) == 3:
            trs = [list(c)]
        else:
            trs = []
            for t in shapely.constrained_delaunay_triangles(p).geoms:
                tr = [key[(int(round(x * Q)), int(round(y * Q)))] for x, y in list(t.exterior.coords)[:3]]
                if _det(V[tr[1]] - V[tr[0]], V[tr[2]] - V[tr[0]]) < 0:
                    tr = [tr[0], tr[2], tr[1]]
                trs.append(tr)
        tri_n.append(len(trs))
        for tr in trs:
            tri_glob.append(tr)
            tri_local.append([loc[v] for v in tr])
    tri = np.array(tri_glob, dtype=np.int64)
    assert (_det(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]) > 0).all(), "a triangle has non-positive area"
    assert max(len(c) for c in ids) < 256
    # neighbours: cells sharing boundary of non-trivial length
    tree = STRtree(polys)
    nbr = [[] for _ in range(k)]
    for i, p in enumerate(polys):
        for j in tree.query(p, predicate="intersects"):
            if j > i and p.boundary.intersection(polys[j].boundary.buffer(4e-5)).length > 2e-4:
                nbr[i].append(int(j)); nbr[j].append(i)
    nbr = [sorted(set(x)) for x in nbr]
    # vertex seam classes: rim, state (cells of two or more states meet), county (two or more cells), else 0
    seam = np.zeros(len(V), dtype=np.uint8)
    r = np.hypot(V[:, 0], V[:, 1])
    for v in range(len(V)):
        near = tree.query(Point(V[v]), predicate="dwithin", distance=4e-5)
        if r[v] > 1 - 3e-5:
            seam[v] = 2
        elif len({cst[j] for j in near}) > 1:
            seam[v] = 1
    anchors = np.array([np.array(p.centroid.coords[0]) for p in polys])
    return dict(V=V, verts=verts.astype(np.int16), ids=ids, polys=polys, tri=tri, tri_local=np.array(tri_local, dtype=np.uint8), tri_n=np.array(tri_n), nbr=nbr, seam=seam, anchors=anchors, repaired=repaired)


def metrics(polys, target_share, key_mask, label, tol):
    a = np.array([p.area for p in polys])
    tot = a.sum()
    tgt = target_share / target_share.sum() * tot
    rel = np.abs(a / tgt - 1)
    return {"layout": label, "tolerance_key_cells": tol, "n_key_cells": int(key_mask.sum()), "n_floor_cells": int((~key_mask).sum()),
            "max_rel_err_key_cells": float(rel[key_mask].max()), "p99_rel_err_key_cells": float(np.percentile(rel[key_mask], 99)),
            "median_rel_err_key_cells": float(np.median(rel[key_mask])), "max_rel_err_all_cells": float(rel.max()),
            "total_misallocation": float(0.5 * np.abs(a - tgt).sum() / tot), "area_ratio_sum": float(tot / np.pi)}


def shape_stats(polys):
    iq = np.array([4 * np.pi * p.area / p.length**2 for p in polys])
    asp = []
    for p in polys:
        x, y = p.minimum_rotated_rectangle.exterior.coords.xy
        l = sorted([np.hypot(x[1] - x[0], y[1] - y[0]), np.hypot(x[2] - x[1], y[2] - y[1])])
        asp.append(l[1] / max(l[0], 1e-12))
    return iq, np.array(asp)


def assemble(out: dict, counties: dict, states: dict) -> tuple[dict, bytes]:
    k = len(out["places_cells"])
    st_idx = {s: i for i, s in enumerate(states["abbr"])}
    cst = np.array([st_idx[s] for s in counties["state"]])
    L = {"places": pack(out["places_cells"], cst), "people": pack(out["people_cells"], cst)}
    share, pure = out["share"], out["share_pure"]
    key = pure >= FLOOR_SHARE
    mp = metrics(L["places"]["polys"], np.full(k, 1.0), np.ones(k, bool), "PLACES", 0.005)
    me = metrics(L["people"]["polys"], share, key, "PEOPLE", 0.01)
    aE = np.array([p.area for p in L["people"]["polys"]])
    me["total_misallocation_vs_pure_adult_share"] = float(0.5 * np.abs(aE / aE.sum() - pure).sum())
    me["floor_cells_max_area_ratio_vs_pure_share"] = float((aE / aE.sum() / pure)[~key].max())
    # ---- state outlines, vertex for vertex between layouts
    sv0, sv1, rings = out["state_V_places"], out["state_V_people"], out["state_rings"]
    q0, q1 = np.round(sv0 * Q).astype(np.int16), np.round(sv1 * Q).astype(np.int16)
    ring_v = np.array([v for r_ in rings for v in r_], dtype=np.uint16)
    ring_start = np.concatenate([[0], np.cumsum([len(r_) for r_ in rings])]).astype(np.uint16)
    # ---- per-state info
    pep = pl.read_csv(RAW / "pep/co-est2025-alldata.csv", encoding="utf8-lossy", infer_schema_length=0, columns=["SUMLEV", "STATE", "REGION"]).filter(pl.col("SUMLEV") == "040")
    reg = {r_["STATE"]: r_["REGION"] for r_ in pep.to_dicts()}
    st_info = []
    for i, ab in enumerate(states["abbr"]):
        cells = np.where(cst == i)[0].tolist()
        info = {"abbr": ab, "fips": states["fips"][i], "region": int(reg[states["fips"][i]]), "cells": len(cells)}
        for nm in ("places", "people"):
            u = unary_union([L[nm]["polys"][c] for c in cells])
            main = max(u.geoms, key=lambda g: g.area) if u.geom_type == "MultiPolygon" else u
            pt = polylabel(main, tolerance=1e-4)
            info[f"label_{nm}"] = [round(pt.x, 5), round(pt.y, 5)]
            info[f"inscribed_radius_{nm}"] = round(float(main.exterior.distance(pt)), 5)
            info[f"area_share_{nm}"] = round(float(u.area / sum(p.area for p in L[nm]["polys"])), 6)
            info[f"components_{nm}"] = len(_components(cells, L[nm]["nbr"]))
        st_info.append(info)
    iqp, aspp = shape_stats(L["places"]["polys"])
    iqe, aspe = shape_stats(L["people"]["polys"])
    shape = {"places": {"iq_max": float(iqp.max()), "iq_median": float(np.median(iqp)), "aspect_max": float(aspp.max()), "aspect_p99": float(np.percentile(aspp, 99))},
             "people": {"iq_max": float(iqe.max()), "iq_median": float(np.median(iqe)), "aspect_max": float(aspe.max()), "aspect_p99": float(np.percentile(aspe, 99)),
                        "cells_aspect_over_10": int((aspe > 10).sum())},
             "bubble_guard": {"definition": "isoperimetric quotient 4*pi*A/P^2 of a cell; a regular hexagon is 0.907, a disc 1.0", "places_cells_above_0.93": int((iqp > 0.93).sum()),
                              "people_cells_above_0.93": int((iqe > 0.93).sum())}}
    outline = {}
    for nm in ("places", "people"):
        rim = L[nm]["seam"] == 2
        rr = np.hypot(L[nm]["V"][rim, 0], L[nm]["V"][rim, 1])
        outline[nm] = {"rim_vertices": int(rim.sum()), "rim_radius_min": float(rr.min()), "rim_radius_max": float(rr.max()),
                       "outline_area_ratio": float(sum(p.area for p in L[nm]["polys"]) / np.pi)}
    outline["polygon_sides"] = NRIM
    outline["note"] = "The rim is a 720-gon inscribed in the unit circle (area ratio 0.99998); every rim vertex lies on the circle to within quantisation."
    # ---- binary sections
    secs = []
    def add(name, arr, dt, note=""):
        secs.append((name, np.asarray(arr), dt, note))
    for nm in ("places", "people"):
        P = L[nm]
        add(f"{nm}_x", delta16(P["verts"][:, 0]), "int16", "delta, wraps mod 65536"); add(f"{nm}_y", delta16(P["verts"][:, 1]), "int16", "delta, wraps mod 65536")
        add(f"{nm}_cell_n", [len(c) for c in P["ids"]], "uint8", "vertices per cell")
        add(f"{nm}_cell_v", delta16(np.array([v for c in P["ids"] for v in c])), "int16", "vertex ids, CCW, delta over the whole stream (wraps mod 65536)")
        add(f"{nm}_tri_n", P["tri_n"], "uint8", "triangles per cell")
        add(f"{nm}_tri", P["tri_local"].ravel(), "uint8", "triangle corners as positions in the cell's own vertex list, CCW triples (constrained Delaunay, no Steiner points)")
        up = [[j for j in c if j > i] for i, c in enumerate(P["nbr"])]
        add(f"{nm}_nbr_n", [len(c) for c in up], "uint8", "higher-numbered neighbours per cell (the relation is symmetric: mirror it)")
        add(f"{nm}_nbr", [d for i, c in enumerate(up) for d in np.diff([i] + c)], "uint16", "neighbour ids j > i sharing boundary with cell i, as gaps: first j - i, then j - previous j")
        add(f"{nm}_vertex_seam", P["seam"], "uint8", "0 county, 1 state, 2 rim")
    add("cell_state", cst.astype(np.uint8), "uint8", "index into states[]")
    add("state_ring_start", ring_start, "uint16", "CSR offsets into the state outline vertex arrays")
    add("state_ring_v", delta16(ring_v), "int16", "vertex ids of each state outline, CCW (index into state_*_x/y), delta over the whole stream (wraps)")
    for nm, qq in (("places", q0), ("people", q1)):
        add(f"state_{nm}_x", delta16(qq[:, 0]), "int16", "delta, wraps mod 65536; same vertex order in both layouts")
        add(f"state_{nm}_y", delta16(qq[:, 1]), "int16", "delta, wraps mod 65536; same vertex order in both layouts")
    blob, table, off = b"", [], 0
    for name, arr, dt, note in secs:
        a_ = np.asarray(arr)
        b = a_.astype(DT[dt]).tobytes()
        table.append({"name": name, "dtype": dt, "offset": off, "count": int(a_.size), "note": note})
        blob += b; off += len(b)
    art = {
        "schema_version": "v1", "tags": {"geometry": "DERIVED", "area_metrics": "DERIVED"},
        "binary": "disc_layout.bin", "endianness": "little", "coordinate_scale": Q, "unit": "unit disc (R = 1); x right, y up; multiply int16 by 1/32767",
        "cells": k, "order": "cells follow counties.json order",
        "layouts": {nm: {"vertices": int(len(L[nm]["V"])), "triangles": int(len(L[nm]["tri"]))} for nm in L},
        "state_outline_vertices": int(len(sv0)),
        "sections": table, "seam_classes": {str(a): b for a, b in SEAM.items()},
        "method": ["PLACES: Albers county positions (Alaska and Hawaii as insets) are spread uniformly over the disc by a density-equalising diffusion flow with a no-flux circular wall; a capacity-constrained power diagram (exact transport weights, 40 Lloyd steps) gives equal-area convex cells; county labels are slid along cell paths until every state is one connected territory; vertex-level least squares removes the last 1e-5 of area error",
                   "PEOPLE, level 1: the 51 state outlines (traced from the PLACES mesh, edges subdivided so seams can bend) are carried by a staged Moser-flow cartogram with a simple-polygon least-squares polish until each state's area is proportional to its adults",
                   "PEOPLE, level 2: inside each state territory the counties are cut out by exact-area recursive bisection (oblique cuts, counties ordered along the cut direction by their positions carried through a piecewise-affine map of the state), so every county has exactly its adult share of its state",
                   "Both layouts are quantised to int16 and re-validated (simple polygons, positive triangles) after quantisation"],
        "weights": {"PLACES": "every county the same area", "PEOPLE": "area proportional to counties.pop18_places (adults 18+); counties with fewer adults than 1e-5 of the total are drawn at that floor"},
        "metrics": {"PLACES": mp, "PEOPLE": me}, "shape": shape, "outline": outline,
        "morph": {"state_outlines_shared_vertices": True, "county_cells_shared_vertices": False,
                  "note": "State outlines correspond vertex for vertex (state_places_*/state_people_*), so state territories can be morphed exactly. County cells do NOT share vertices between the layouts: a fixed-adjacency polygon mesh cannot realise a 3000:1 area range without folding (see DATA_CONTRACTS.md, DR-1), so each layout has its own exact tessellation. For a county-level transition use cell centroids (mean of the cell polygon) and a cross-fade."},
        "connectivity": {"states_disconnected_places": [s["abbr"] for s in st_info if s["components_places"] > 1], "states_disconnected_people": [s["abbr"] for s in st_info if s["components_people"] > 1],
                         "contiguity_slides": out["contiguity_slides"], "counties_moved_from_seed_cell": out["counties_moved"],
                         "note": "Every state is one connected territory in both layouts. Hawaii's islands and Alaska are placed beside one another (insets), so contiguity here is an artefact of equal-area cells, not geography."},
        "quantisation_repaired_cells": {nm: L[nm]["repaired"] for nm in L},
        "people_build": {"state_outline_max_rel_err": float(np.abs(out["state_err"]).max()), "fragmented_cells": out["people_stats"]["fragmented_cells"]},
        "states": st_info, "regions": REGIONS,
    }
    art["_L"] = L   # stripped by the caller
    return art, blob


def decode(art: dict, blob: bytes) -> dict:
    """What the client does: read sections, undo the int16 delta coding, scale to the unit disc."""
    s = {}
    for sec in art["sections"]:
        s[sec["name"]] = np.frombuffer(blob, dtype=np.dtype(DT[sec["dtype"]]), count=sec["count"], offset=sec["offset"])
    out = {}
    for nm in ("places", "people"):
        cn = s[f"{nm}_cell_n"].astype(int)
        cv = undelta16(s[f"{nm}_cell_v"]).astype(np.uint16).astype(int)
        cs = np.concatenate([[0], np.cumsum(cn)])
        nn = s[f"{nm}_nbr_n"].astype(int)
        gaps = s[f"{nm}_nbr"].astype(int)
        ns = np.concatenate([[0], np.cumsum(nn)])
        nbr = [[] for _ in range(len(nn))]
        for i in range(len(nn)):
            prev = i
            for g in gaps[ns[i]:ns[i + 1]]:
                prev += int(g)
                nbr[i].append(prev); nbr[prev].append(i)
        nbr = [sorted(x) for x in nbr]
        tn = s[f"{nm}_tri_n"].astype(int)
        tl = s[f"{nm}_tri"].astype(int).reshape(-1, 3)
        ts = np.concatenate([[0], np.cumsum(tn)])
        cells = [cv[cs[i]:cs[i + 1]].tolist() for i in range(len(cn))]
        tri = np.array([[cells[i][j] for j in t] for i in range(len(cn)) for t in tl[ts[i]:ts[i + 1]]])
        out[nm] = {"V": np.stack([undelta16(s[f"{nm}_x"]), undelta16(s[f"{nm}_y"])], 1).astype(float) / Q,
                   "cells": cells, "nbr": nbr, "tri": tri, "seam": s[f"{nm}_vertex_seam"].astype(int)}
    out["cell_state"] = s["cell_state"].astype(int)
    rs = s["state_ring_start"].astype(int)
    rv = undelta16(s["state_ring_v"]).astype(np.uint16).astype(int)
    out["state_rings"] = [rv[rs[i]:rs[i + 1]].tolist() for i in range(len(rs) - 1)]
    for nm in ("places", "people"):
        out[f"state_{nm}"] = np.stack([undelta16(s[f"state_{nm}_x"]), undelta16(s[f"state_{nm}_y"])], 1).astype(float) / Q
    return out
