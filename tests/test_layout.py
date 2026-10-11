"""DR-1: the disc layouts. Bounds are justified in comments; metrics come from the decoded int16 binary, as the client sees it."""
import gzip
import json

import numpy as np
import pytest
from shapely.geometry import Polygon

from pipelines import layout_artifact as LA
from pipelines.common import PUBLIC

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def lay():
    art = json.loads((PUBLIC / "disc_layout.json").read_text())
    blob = (PUBLIC / "disc_layout.bin").read_bytes()
    d = LA.decode(art, blob)
    d["polys"] = {nm: [Polygon(d[nm]["V"][c]) for c in d[nm]["cells"]] for nm in ("places", "people")}
    return art, blob, d


def test_budget(lay):
    art, blob, _ = lay
    total = len(gzip.compress(blob)) + len(gzip.compress((PUBLIC / "disc_layout.json").read_bytes()))
    assert total <= 200_000, total          # the brief's budget: about 200 KB gzipped, binary plus description


def test_places_equal_area(lay):
    _, _, d = lay
    a = np.array([p.area for p in d["polys"]["places"]])
    # int16 grid 1/32767: a vertex moves <= 1.5e-5, a cell of area pi/3144 and perimeter ~0.11 changes by <= 0.17 percent; solver adds 1e-5
    assert np.abs(a / a.mean() - 1).max() < 0.005
    assert 0.5 * np.abs(a / a.sum() - 1 / 3144).sum() < 0.002          # total misallocation (the sketch had 13.6 percent)


def test_people_area_proportional_to_adults(lay):
    art, _, d = lay
    c = json.loads((PUBLIC / "counties.json").read_text())
    pure = np.array(c["pop18_places"], float); pure /= pure.sum()
    share = np.maximum(pure, 1e-5); share /= share.sum()
    a = np.array([p.area for p in d["polys"]["people"]]); a = a / a.sum()
    key = pure >= 1e-5
    # smallest key cell has area ~3e-5: a 1.5e-5 vertex move on its ~0.02 perimeter is up to 1 percent, so 1 percent is the bound for cells >= 1e-5
    assert np.abs(a / share - 1)[key].max() < 0.01
    assert 0.5 * np.abs(a - pure).sum() < 0.002                       # total misallocation vs pure adult share, floor cells included (sketch: 22 percent)
    assert (~key).sum() == 216 and art["metrics"]["PEOPLE"]["n_floor_cells"] == 216
    assert (a[~key] > 0.99 * pure[~key]).all() and np.median(a[~key] / pure[~key]) > 1.3          # floor cells are drawn at least as large as their adults (the over-statement is one-sided and counted)


def test_published_metrics_match_decoded(lay):
    art, _, d = lay
    a = np.array([p.area for p in d["polys"]["places"]])
    assert abs(art["metrics"]["PLACES"]["max_rel_err_key_cells"] - np.abs(a / a.mean() - 1).max()) < 2e-4


def test_tilings_have_no_overlap_or_gap(lay):
    import shapely
    _, _, d = lay
    for nm in ("places", "people"):
        ps = d["polys"][nm]
        # PLACES shares every vertex (exact); PEOPLE cells of different states meet along a seam with their own vertices, each rounded to the 3e-5 grid:
        # seam length ~20 x half a grid step 1.5e-5 = 3e-4 of area, i.e. under 0.02 px at R = 640
        assert abs(shapely.union_all(ps).area / sum(p.area for p in ps) - 1) < (1e-9 if nm == "places" else 2e-4)
        assert abs(sum(p.area for p in ps) / np.pi - 1) < 5e-5            # the 720-gon inscribed in the circle
        assert all(p.is_valid for p in ps)


def test_outline_is_a_circle(lay):
    _, _, d = lay
    for nm in ("places", "people"):
        rim = d[nm]["seam"] == 2
        r = np.hypot(d[nm]["V"][rim, 0], d[nm]["V"][rim, 1])
        assert r.min() > 1 - 3e-5 and r.max() < 1 + 3e-5                # int16 grid is 3e-5
        assert rim.sum() >= 600
        # every cell touching the rim has all its rim vertices on the circle; nothing else lies outside it
        assert np.hypot(d[nm]["V"][:, 0], d[nm]["V"][:, 1]).max() < 1 + 3e-5


def test_states_contiguous_and_labelled(lay):
    art, _, d = lay
    for nm in ("places", "people"):
        for si in range(51):
            cells = np.where(d["cell_state"] == si)[0].tolist()
            assert len(LA._components(cells, d[nm]["nbr"])) == 1, (nm, art["states"][si]["abbr"])
    for s in art["states"]:
        assert s["components_places"] == 1 and s["components_people"] == 1 and s["region"] in (1, 2, 3, 4)
        for nm in ("places", "people"):
            x, y = s[f"label_{nm}"]
            assert np.hypot(x, y) < 1 and s[f"inscribed_radius_{nm}"] > 0
    assert sum(s["cells"] for s in art["states"]) == 3144


def test_state_outlines_correspond_and_follow_adults(lay):
    art, _, d = lay
    c = json.loads((PUBLIC / "counties.json").read_text())
    assert len(d["state_places"]) == len(d["state_people"]) == art["state_outline_vertices"]
    adults = np.array(c["pop18_places"], float)
    pure = np.maximum(adults / adults.sum(), 1e-5)
    pure = pure / pure.sum()
    st = np.array(c["state"])
    for s in art["states"]:
        want = pure[st == s["abbr"]].sum()
        assert abs(s["area_share_people"] / want - 1) < 0.01, s["abbr"]
        assert abs(s["area_share_places"] - s["cells"] / 3144) < 0.002


def test_shape_guards(lay):
    art, _, d = lay
    sh = art["shape"]
    # PLACES: regular, hexagon-like cells. The sketch's failure modes: sawtooth and round bubbles
    assert sh["places"]["aspect_max"] < 2.0 and sh["places"]["iq_max"] < 0.95 and sh["bubble_guard"]["places_cells_above_0.93"] == 0
    # PEOPLE: cells must stretch to hold 3000:1 area ranges; slivers are bounded and counted
    assert sh["people"]["aspect_p99"] < 8 and sh["people"]["aspect_max"] < 40 and sh["people"]["cells_aspect_over_10"] <= 10
    assert sh["bubble_guard"]["people_cells_above_0.93"] <= 3


def test_triangles_and_neighbours(lay):
    _, _, d = lay
    for nm in ("places", "people"):
        V, tri = d[nm]["V"], d[nm]["tri"]
        a = 0.5 * ((V[tri[:, 1], 0] - V[tri[:, 0], 0]) * (V[tri[:, 2], 1] - V[tri[:, 0], 1]) - (V[tri[:, 2], 0] - V[tri[:, 0], 0]) * (V[tri[:, 1], 1] - V[tri[:, 0], 1]))
        assert (a > 0).all() and abs(a.sum() / sum(p.area for p in d["polys"][nm]) - 1) < 1e-6
        nb = d[nm]["nbr"]
        assert all(i in nb[j] for i in range(0, 3144, 37) for j in nb[i]) and min(len(x) for x in nb) >= 1


def test_morph_flags_are_honest(lay):
    art, _, _ = lay
    assert art["morph"]["state_outlines_shared_vertices"] is True and art["morph"]["county_cells_shared_vertices"] is False
