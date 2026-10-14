# Testing (data layer)

`uv run pytest -q` runs 51 tests in about 20 s (artifact tests need the built artifacts and raw files; deselect with `-m "not slow"`).
- tests/test_engine.py: crude vs age-adjusted guard, EB nulls and shrinkage sanity, planted-tau recovery, roll-up coverage, Erlang closed forms (c=1, c=2), independent log-gamma check, Little's law, c=5000, event simulation, parity vectors reproduce the engine, LOS rescales time only.
- tests/test_artifacts.py: schema validation of all 53 files, sizes under 400 KB gz, no U+2014/U+2015, suppression never imputed, status semantics (PA/KY), 300 raw rows equal published values, EB never replaces raw, reconciliation passes, county to state bed and population roll-ups, correlation symmetry and typing, verbatim caveats and tags, no CHR source, geometry alignment, NHSN series breaks, deterministic rebuild.
- tests/test_cleaning.py: ledger accounts for every dropped row, POS scope arithmetic, manifest sha256 equals raw files.
`pipelines/validation.py` records 15 executable checks into `validation.json`. Site-side tests (Vitest, Playwright, axe) belong to the site phases.
- tests/test_layout.py (DR-1): budget 200 KB gzipped, PLACES area error under 0.5 percent (int16 grid bound derived in the comment), PEOPLE key cells under 1 percent and total misallocation under 0.2 percent against the pure adult share (sketch: 13.6 and 22 percent), tilings, circle outline within the grid, both layouts connected per state, state outlines follow adults within 1 percent, shape guards (aspect, bubble), triangles fill cells, neighbours symmetric, honest morph flags.
- tests/test_requests.py (DR-3..DR-11): lens size and decoding, chips, wide-CI counts, facts (adults 262,083,034; hero county; top-N), queue controls, S05 concordance recomputed from the lens files, roll-up flag, week strip equals the NHSN series, absence reason not invented.

## Site (P08 frontend)
`cd site`: `npm run typecheck`, `npm run lint`, `npm test` (Vitest), `npm run build`, `node tests/serve.mjs` (production preview, port 4381), `npx playwright test --workers 1`.

| Suite | What it proves |
|---|---|
| `src/model/model.test.ts` | 3,144 cells; PLACES equal area within the published error; PEOPLE area within 1% of adult share (262,083,034 adults); triangles cover each cell; 51 state outlines enclose the disc; lens status counts equal `measures[]` for all 40 measures in both types (published, not in release, suppressed, wide); Kentucky and Pennsylvania are exactly the unpublished counties; EB shrinkage mean equals the published mean; Erlang-C reproduces every `capacity_test_vectors` case; client Spearman and concordance equal the published S05 pairs; the cross-filter invariants (no unpublished cell is lit, every lit colour equals its decile ramp stop, zero-bed counties blank, Connecticut hatched) |
| `e2e/qa.spec.ts` | ledger of absence equals the artifacts; zero external requests and console errors across every scene; MEASURE, WEIGHT/TYPE (forbidden pair disabled and reset), RAW/SMOOTHED, S05 rho on screen equals the published value, S06 readouts equal the Erlang-C module and an unstable queue is reported, THE SLIDE find-a-county, inspector, reset and URL; whole-document collision walk and the 10 px text floor at 1440, 1280, 768, 390, 375, 360; no sideways scroll; pixel text contrast; axe (motion and reduced motion); reduced-motion flow |
