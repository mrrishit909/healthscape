# Healthscape: the geography of wellbeing

Project 08 of The Data Frontier. CDC PLACES model-based health estimates for 3,144 US counties, reconciled with Census population, CMS hospital beds and CDC NHSN capacity, drawn as one disc of light ("the Tissue") in which every county's area is its adults. Absences are left absent: 187 counties are not in the 2023 release (Kentucky and Pennsylvania) and one is suppressed (Loving County, TX).

**Live site:** https://mrrishit909.github.io/healthscape/ (after release; see `docs/DEPLOYMENT.md`).

## What is inside

- `pipelines/`, `analytics/`, `tests/`, `data/`: the Python data layer (fetch, clean, empirical-Bayes smoothing, Erlang-C, equal-area and population-weighted disc layouts, JSON artifacts with schemas).
- `site/`: the static site (Vite, React, TypeScript, Canvas 2D, Lenis). Everything is precomputed; the only in-browser computation is the Erlang-C queue (parity-tested against Python vectors) and a Spearman correlation (checked against the published pairs).
- `docs/`: PROBLEM, DATA_SOURCES, DATA_CONTRACTS, METHODOLOGY, ARCHITECTURE, VISUAL_DESIGN, MOTION_SYSTEM, TESTING, LIMITATIONS, DEPLOYMENT.

## Reproduce

```
uv sync
uv run python -m pipelines.run_all      # fetch, clean, analyse, publish, validate
uv run pytest -q
cd site && npm ci && npm run typecheck && npm run lint && npm test && npm run build
node tests/serve.mjs                    # production preview on :4381
npx playwright test --workers 1
```

## Honesty rules

Estimates are model-based and are never counts of people. Crude and age-adjusted values are never mixed. Smoothed values are DERIVED and shown beside the raw value. Associations are not causal. The queue is SIMULATED, a teaching model with no individual advice. Nothing here is medical advice. Attribution: CDC PLACES (public domain), US Census Bureau PEP, CMS Provider of Services, CDC NHSN; no endorsement by any source is implied.
