# Testing (data layer)

`uv run pytest -q` runs 28 tests in about 20 s (artifact tests need the built artifacts and raw files; deselect with `-m "not slow"`).
- tests/test_engine.py: crude vs age-adjusted guard, EB nulls and shrinkage sanity, planted-tau recovery, roll-up coverage, Erlang closed forms (c=1, c=2), independent log-gamma check, Little's law, c=5000, event simulation, parity vectors reproduce the engine, LOS rescales time only.
- tests/test_artifacts.py: schema validation of all 53 files, sizes under 400 KB gz, no U+2014/U+2015, suppression never imputed, status semantics (PA/KY), 300 raw rows equal published values, EB never replaces raw, reconciliation passes, county to state bed and population roll-ups, correlation symmetry and typing, verbatim caveats and tags, no CHR source, geometry alignment, NHSN series breaks, deterministic rebuild.
- tests/test_cleaning.py: ledger accounts for every dropped row, POS scope arithmetic, manifest sha256 equals raw files.
`pipelines/validation.py` records 15 executable checks into `validation.json`. Site-side tests (Vitest, Playwright, axe) belong to the site phases.
