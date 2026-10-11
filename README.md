# Healthscape: the geography of wellbeing

Data layer for project 08 of The Data Frontier: CDC PLACES county health estimates reconciled with Census population, CMS hospital beds and CDC NHSN capacity, published as versioned JSON for a static site. See `docs/` (PROBLEM, DATA_SOURCES, DATA_CONTRACTS, METHODOLOGY, LIMITATIONS, TESTING).

```
uv sync
uv run python -m pipelines.run_all   # fetch, clean, analyse, publish, validate
uv run pytest -q
```
Raw data goes to `data/raw/` (gitignored). Artifacts are written to `site/public/data/`. Estimates are model-based, associations are not causal, and the capacity scenario is SIMULATED and gives no individual advice.
