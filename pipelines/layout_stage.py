"""Run (or load from cache) the DR-1 layout solve and attach disc_layout.json / .bin to the artifact dict."""
from __future__ import annotations

import hashlib
import pickle

from pipelines import layout, layout_artifact
from pipelines.common import INTERIM, ROOT

SRC = ["analytics/flow.py", "analytics/tessellate.py", "analytics/albers.py", "pipelines/layout.py", "pipelines/people.py", "pipelines/cartogram.py"]


def cache_key(counties: dict) -> str:
    h = hashlib.sha256()
    for k in ("fips", "lon", "lat", "state", "pop18_places"):
        h.update(repr(counties[k]).encode())
    for f in SRC:
        h.update((ROOT / f).read_bytes())
    return h.hexdigest()[:16]


def run(out: dict, verbose=False) -> dict:
    C, S = out["counties"], out["states"]
    cp = INTERIM / f"layout_{cache_key(C)}.pkl"
    if cp.exists():
        sol = pickle.loads(cp.read_bytes())
    else:
        sol = layout.build(C, verbose=verbose)
        INTERIM.mkdir(parents=True, exist_ok=True)
        for old in INTERIM.glob("layout_*.pkl"):
            old.unlink()
        cp.write_bytes(pickle.dumps(sol))
    art, blob = layout_artifact.assemble(sol, C, S)
    out["_layout_packed"] = art.pop("_L")
    out["disc_layout"] = art
    out["_disc_layout_bin"] = blob
    out["_layout_solution"] = sol
    m = art["metrics"]
    F = out["facts"]["facts"]
    F["layout_places_max_rel_area_err"] = {"value": round(m["PLACES"]["max_rel_err_key_cells"], 5), "unit": "relative error", "tag": "DERIVED", "note": "largest county cell area error in the PLACES layout, after int16 quantisation"}
    F["layout_people_max_rel_area_err"] = {"value": round(m["PEOPLE"]["max_rel_err_key_cells"], 5), "unit": "relative error", "tag": "DERIVED", "note": "largest area error of a county cell holding at least 1e-5 of the adults, vs its adult share"}
    F["layout_people_total_misallocation"] = {"value": round(m["PEOPLE"]["total_misallocation_vs_pure_adult_share"], 5), "unit": "share of the disc", "tag": "DERIVED", "note": "half the sum of |cell area share - adult share| over all 3,144 counties, including the 216 counties drawn at the floor"}
    F["layout_people_floor_counties"] = {"value": m["PEOPLE"]["n_floor_cells"], "unit": "counties", "tag": "DERIVED", "note": "counties with fewer adults than 1e-5 of the total; drawn at 1e-5 of the disc, so their cell is larger than their adult share"}
    out["meta"]["artifacts"] = sorted(k for k in out if not k.startswith("_")) + ["validation", "disc_layout.bin"]
    return out
