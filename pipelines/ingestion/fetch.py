"""Fetch the five public sources (all keyless). Idempotent: cached under data/raw. Writes data/manifests/raw_manifest.json.

Polite sequential requests with retries. The CDC CSV responses carry no Last-Modified, so the Socrata view JSON
(`rowsUpdatedAt`, licenseId) is saved next to each CSV and recorded in the manifest.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import time

import requests

from pipelines.common import (GEO_URL, MANIFEST, NHSN_ID, NHSN_URL, PEP_URL, PLACES_ID, PLACES_URL, POS_LAYOUT_URL, POS_URL, RAW, write_json)

UA = {"User-Agent": "healthscape-research/1.0 (portfolio project; contact via GitHub mrrishit909)"}
POS_LICENCE_EVIDENCE = ("data.cms.gov catalog https://data.cms.gov/data.json, dataset 'Provider of Services File - Quality Improvement and Evaluation System : 2026-04-01', "
                        "distribution.license = https://www.usa.gov/government-works (read 2026-10-11; not a CMS reuse-policy page)")

FILES = [  # (id, relative path, url, extra)
    ("places", "places/places_county_2025.csv", PLACES_URL, {}),
    ("places_view", "places/swc5-untb.view.json", f"https://data.cdc.gov/api/views/{PLACES_ID}.json", {}),
    ("pep", "pep/co-est2025-alldata.csv", PEP_URL, {}),
    ("pos", "pos/Hospital_and_other.DATA.Q2_2026.csv", POS_URL, {"licence_evidence": POS_LICENCE_EVIDENCE}),
    ("pos_layout", "pos/layout.pdf", POS_LAYOUT_URL, {"note": "MAR23 layout edition; older than the data"}),
    ("nhsn", "nhsn/nhsn.csv", NHSN_URL, {}),
    ("nhsn_view", f"nhsn/{NHSN_ID}.view.json", f"https://data.cdc.gov/api/views/{NHSN_ID}.json", {}),
    ("geo", "geo/cb_2024_us_county_20m.zip", GEO_URL, {}),
]


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url: str, tries: int = 5) -> bytes:
    for i in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=180)
            if r.status_code == 200:
                return r.content
            print(f"  HTTP {r.status_code} {url}", file=sys.stderr)
        except requests.RequestException as e:
            print(f"  {type(e).__name__} {url}", file=sys.stderr)
        time.sleep(2 ** i)
    raise RuntimeError(f"giving up on {url}")


def run() -> None:
    old = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {"files": []}
    prev = {f["id"]: f for f in old["files"]}
    mf = {"retrieved_at": now(), "files": [], "failures": []}
    for fid, rel, url, extra in FILES:
        path = RAW / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fresh = not path.exists()
            if fresh:
                tmp = path.with_suffix(path.suffix + ".part")
                tmp.write_bytes(get(url))
                tmp.replace(path)
            b = path.read_bytes()
            sha = hashlib.sha256(b).hexdigest()
            rec = {"id": fid, "path": f"data/raw/{rel}", "url": url, "bytes": len(b), "sha256": sha, **extra}
            p = prev.get(fid)
            rec["retrieved_at"] = p["retrieved_at"] if p and p["sha256"] == sha else now()
            if fid.endswith("_view"):
                v = json.loads(b)
                rec.update(rows_updated_at=dt.datetime.fromtimestamp(v["rowsUpdatedAt"], dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), licence_id=v.get("licenseId"), attribution=v.get("attribution"))
            mf["files"].append(rec)
        except Exception as e:  # recorded, never hidden
            mf["failures"].append({"id": fid, "url": url, "error": str(e)[:300]})
    if old["files"] and [(f["id"], f["sha256"]) for f in old["files"]] == [(f["id"], f["sha256"]) for f in mf["files"]]:
        mf["retrieved_at"] = old["retrieved_at"]
    write_json(MANIFEST, mf, compact=False)
    print(f"{len(mf['files'])} files, {len(mf['failures'])} failures")
    if mf["failures"]:
        raise SystemExit(1)


if __name__ == "__main__":
    run()
