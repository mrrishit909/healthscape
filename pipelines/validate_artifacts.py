"""Validate every published artifact against data/contracts/*.schema.json. Exit non-zero on any failure."""
from __future__ import annotations

import json
import sys

from jsonschema import Draft202012Validator

from pipelines.common import CONTRACTS, MEASURE_IDS, PUBLIC


def run() -> list[str]:
    errs = []
    for sc in sorted(CONTRACTS.glob("*.schema.json")):
        name = sc.name.removesuffix(".schema.json")
        v = Draft202012Validator(json.loads(sc.read_text()))
        files = [PUBLIC / "estimates" / f"{m}.json" for m in MEASURE_IDS] if name == "estimate" else [PUBLIC / "lens" / f"{m}.json" for m in MEASURE_IDS] if name == "lens" else [PUBLIC / f"{name}.json"]
        for f in files:
            if not f.exists():
                errs.append(f"{name}: {f.name} missing")
                continue
            for e in list(v.iter_errors(json.loads(f.read_text())))[:5]:
                errs.append(f"{f.name}: {'/'.join(map(str, e.absolute_path))[:80]}: {e.message[:160]}")
    return errs


if __name__ == "__main__":
    e = run()
    print("\n".join(e) or "all artifacts valid")
    sys.exit(1 if e else 0)
