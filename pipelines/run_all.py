"""End-to-end: contracts -> fetch (cached) -> clean -> publish -> validation -> schema check. `uv run python -m pipelines.run_all`"""
import sys
import time

from pipelines import contracts, extras, layout_stage, publish, validate_artifacts, validation
from pipelines.cleaning import clean
from pipelines.common import PUBLIC, write_json
from pipelines.ingestion import fetch

if __name__ == "__main__":
    t = time.time()
    contracts.run()
    fetch.run()
    clean.clean()
    out = publish.build()
    extras.apply(out)
    layout_stage.run(out, verbose=True)
    out["validation"] = validation.run(out)
    sizes = publish.write(out)
    errs = validate_artifacts.run()
    print("\n".join(errs) or "all artifacts valid", f"| max gzip {max(sizes.values()) / 1024:.0f} KB ({max(sizes, key=sizes.get)}) | validation {'pass' if out['validation']['all_passed'] else 'FAIL'} | {time.time() - t:.0f}s")
    sys.exit(1 if errs or not out["validation"]["all_passed"] else 0)
