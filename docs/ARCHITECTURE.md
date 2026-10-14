# Architecture

```
raw (CDC PLACES, Census PEP, CMS POS, NHSN) --pipelines--> interim parquet --analytics--> site/public/data/*.json (+ schemas)
                                                                                    |
                                          static Vite build (base /healthscape/) <--+
```

## Data layer
Python (uv, polars, numpy, scipy). Every dropped row is counted in `reconciliation.json`. Artifacts are validated against JSON Schemas in `data/contracts/`, each under 400 KB gzipped. Per-measure **lens files** (`lens/<ID>.json`) carry value, wide-interval flag, EB delta and shrinkage as base64 typed arrays so one measure loads in one small request.

## Layout
`disc_layout.bin` holds two exact tessellations of the unit disc: PLACES (equal area, shared vertices) and PEOPLE (area proportional to adults, a diffusion cartogram). County cells do not share vertices between layouts, so the weight change is a cross-fade of two exact tilings, state outlines correspond vertex for vertex.

## Site
- `src/model`: `layout.ts` (decoder, shoelace areas), `lens.ts` (decoder, decile position), `erlang.ts` (Erlang-B by recursion, Erlang-C), `stats.ts` (Spearman, concordance). Pure, tested against the shipped metrics and vectors.
- `src/graphics`: `tissue.ts` (Canvas 2D renderer: cells, county seams as a dip in light, state and region seams as absences of light, hatches for the three absence kinds, lamp, bloom), `cells.ts` (pure selectors from the one view store to per-cell colour and status), `ward.ts` (equal-area annular bed cells), `palette.ts` (violet and aqua ramps, luminance matched).
- `src/app`: `view.ts` is the single store `{measure, type, weight, values, surface, dim, alpha, ward, selected, echoStart}`. The disc, caption, legend, ledger, inspector and the URL derive from it. `TissueLayer.tsx` is one fixed canvas with a camera (centre linear, radius log) and a draw loop that only paints when something changed. `timeline.ts` is the S00 Division and Relight as a pure function of time, reused by S08's echo.
- `src/scenes`: S02 deck, S03a, S03b, S04, S05, S06 (beds, week strip, Ward), S07 argument stack, THE SLIDE, S08, county inspector. Pinned tracks apply their stepped state from scroll progress and again when the active scene changes after a direct jump.
- Tracks, Lenis scroll engine, nav, reveal and state UI are the shared shell of The Data Frontier (ported from project 07).

## States
Every artifact fetch has initial, loading, ready, error with RETRY and empty states (`StateUI`). A WebGL context is not used; Canvas 2D is the renderer.
