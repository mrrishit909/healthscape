# Methodology

Reproduce everything with `uv run python -m pipelines.run_all` (about 30 s once raw files are cached). Tags: OBSERVED, DERIVED, SIMULATED.

## 1. Cleaning (OBSERVED -> typed tables)
- PLACES: drop the national row (LocationID 59), keep it for reconciliation. Map `Data_Value_Type` to `crude` / `age_adjusted`, asserting the only two values. Assert unique (county, measure, type), `%` unit, values inside their own limits, and that a null value coincides exactly with the `*` suppression footnote. Nothing is imputed.
- PEP: counties (SUMLEV 050) and states (040); FIPS = STATE + COUNTY.
- POS: active hospitals (category 01, termination 00). Foreign and territory facilities excluded and counted. FIPS = state + county codes; one documented remap (51515 to 51019). Hospitals without a valid county remain in state totals as "unassigned". A null bed field is treated as 0 beds and counted (6 hospitals).
- NHSN: 50 states, DC and USA; weeks up to the pinned cutoff.
- Every step writes rows in, rows out and the reason to `data/manifests/cleaning_ledger.json`.

## 2. Typed rates
`analytics/rates.py` defines `Typed(type, values)` and `assert_same_type`. Correlation, EB smoothing and roll-up take `Typed` inputs; mixing crude and age-adjusted raises `MixedRateTypeError`. Artifacts have `crude` and `age_adjusted` keys, never a type column.

## 3. Instability flags (DERIVED)
- `pop_class` from the PLACES population: 0 under 50 (suppressed), 1 under 1,000, 2 under 5,000, 3 otherwise. Thresholds are our choice and documented in `meta.thresholds`.
- `wide_ci`: 95% interval width above 2x the national median width for that measure and type.

## 4. Empirical-Bayes smoothing (DERIVED)
Normal-normal model on each measure and type separately. Standard error s_i = (high - low) / (2 * 1.96), floored at 0.05 because limits are rounded to 0.1. Counties are grouped by state: theta_i ~ N(mu_state, tau^2). tau^2 is a pooled within-state DerSimonian-Laird moment estimator (closed form, no RNG). mu_state is the precision-weighted state mean with weights 1/(s^2 + tau^2). Shrinkage B_i = s_i^2 / (s_i^2 + tau^2); smoothed = B_i * mu + (1 - B_i) * y_i; posterior sd = sqrt(B_i * tau^2). All of B, smoothed and sd are published. Raw estimates are never replaced. Suppressed or unpublished cells stay null.
Findings: median tau across measures is 1.56 percentage points, median mean shrinkage 0.27, and the largest single shift is 21.6 points (uninsured rate in Starr County, TX: a genuine outlier with a wide interval pulled toward the Texas mean). EB over-shrinks real extremes when the prior has no covariates, which is why the site shows raw first. A planted-tau simulation recovers tau within 15%.

## 5. Roll-ups and reconciliation (DERIVED)
- County to state: mean weighted by adults 18+ (PLACES `TotalPop18plus`); value is null when under 99% of the state's adults are in published counties; coverage is published. Weight is approximate for subgroup measures.
- Exact checks: county sets equal across PLACES, PEP, boundaries; PEP counties sum to PEP states; PLACES populations sum to the PLACES national row; county beds plus unassigned equal POS in-scope beds; state beds sum to the total.
- Drift check (not an error): PLACES population vs PEP 2023 (vintage 2025).
- Approximate check: adult-weighted county mean vs the PLACES US row, tolerance 3.0 pp, observed maximum 2.49 pp (COLON_SCREEN). The US row is a separate national estimate, not a county sum, and subgroup weights and the PA/KY gap add scope noise.
- POS vs NHSN is a ratio (median 1.68), not an equality: POS counts all certified hospital types including federal, psychiatric and long-term; NHSN counts acute care and critical access reporters.

## 6. Beds per 1,000
Beds (POS `BED_CNT`) divided by PEP 2025 population, stated on every artifact. General-acute (subtypes 01, 06, 11, 28), specialty and federal groups are published separately. Beds are placed where the hospital is.

## 7. Correlations
Spearman across counties, pairwise complete on published values, n per pair, separate matrices per rate type, top pairs with n at least 100. Beds-vs-measure associations use general-acute beds per 1,000 (Connecticut excluded). Always "not causal"; PLACES measures share model inputs, which inflates correlations.

## 8. Capacity scenario (SIMULATED)
M/M/c with offered load a = lambda * LOS, rho = a / c. Erlang-B by the stable recursion B(k) = a B(k-1) / (k + a B(k-1)); Erlang-C P_wait = B / (1 - rho (1 - B)); Wq = P_wait * LOS / (c - a); Ls = Lq + a (Little). Unstable cases (a >= c) return null waits and a defined blocking probability. Checks: c=1 and c=2 closed forms, independent log-gamma evaluation, Little's law, c = 5000, and an event simulation. `capacity_test_vectors.json` holds 25 vectors with an algorithm description for the TypeScript port.
Scale: one pooled queue of state size shows almost no waiting until occupancy is near 100%, so presets are hospital-sized quantiles from POS. Seeding load from occupancy makes probabilities depend only on c and rho; length of stay only rescales time. No individual advice is given anywhere.

## 9. Geometry
Census 20m county polygons, state/territory filter, `shapely.coverage_simplify` at 0.01 degrees (topology preserving), coordinates rounded to 3 decimals, representative points as county positions. Aleutian counties cross the antimeridian (max longitude about 179.8).


## 10. Disc layouts (DR-1)
`pipelines/layout.py`, `pipelines/people.py`, `pipelines/cartogram.py`, `pipelines/layout_artifact.py`; analytics in `analytics/flow.py` and `analytics/tessellate.py`. Deterministic; the solve takes about five minutes and is cached in `data/interim` keyed by a hash of the inputs and the source files.
- **PLACES.** Albers positions (Alaska and Hawaii as insets) are spread uniformly over the disc by a Gastner-Newman diffusion flow on a pixel grid whose Laplacian has no links across the circle (no flux), with a tangential-velocity wall at the rim. A power diagram with exact semi-discrete transport weights (Newton on the dual, edge lengths from the diagram) and 40 capacity-constrained Lloyd steps gives 3,144 equal-area convex cells inside a 720-gon rim. Vertices closer than 0.006 are merged. Because equal-area cells are interchangeable, county labels are slid along cell paths until each state is one connected territory with no enclosed state (a greedy search accepting a slide only when a fragment cost drops, with annealed retries). Vertex-level Levenberg-Marquardt (positions, rim vertices kept on the circle, steps trust-limited to a third of the shortest incident edge, no cell may become non-simple) brings the areas to 1e-5.
- **PEOPLE level 1 (states).** The 51 state outlines are traced from the conforming PLACES mesh and every seam edge gets a midpoint so seams can bend. A staged cartogram (24 stages, targets moving geometrically from the current areas to the targets) alternates a Moser flow on a 512 grid (one Poisson solve with Neumann boundary; v = grad u / rho_t with rho_t = (1-t) rho_0 + t rho_mean; exact for the blurred density, a diffeomorphism) with tiny-loop repair and a simple-polygon least-squares polish. Final polish with a curvature regulariser brings every state to within 0.04 percent of its target (the sum of its counties' floored adult shares).
- **PEOPLE level 2 (counties).** County positions are carried into the new territories by a piecewise-affine map of each state (constrained Delaunay triangles of the PLACES outline mapped to the same triangles of the PEOPLE outline). Each territory is then cut by exact-area recursive bisection: counties are ordered along the cut direction by their carried positions, the direction (66 candidates around the territory's long axis) and the split index are chosen so no side is disconnected, no cell encloses another, and, where a side is a single county, the new cell is as compact as possible; the cut offset is found by bisection on the clipped area, and geometry is snapped to 1e-11 to remove zero-width slits. Counties with fewer adults than 1e-5 of the total are given 1e-5 so that no cell is below about 3.6 pixels at R = 640; this over-states them (counted).
- **Quantisation and checks.** Coordinates are rounded to int16 (R = 32767 units), shared where identical, ordered along a Morton curve and delta coded (wrapping). Every cell is re-validated as a simple polygon after rounding (two sliver cells, Cheyenne CO and Cotton OK, had their folded tips removed), triangles come from a constrained Delaunay triangulation of each cell and are stored as local indices, and every metric is recomputed from the decoded binary.
- **Rejected approaches** are listed in DATA_CONTRACTS.md (DR-1).

## 11. Lens files, S05 pairs, week strip (DR-3, DR-8, DR-10)
Lens arrays are fixed-point (tenths of a percent, hundredths for the EB delta, 254 steps for shrinkage) with sentinels for suppressed and not-published, byte-plane split before base64 so gzip sees smooth planes. S05 pairs are chosen across categories among pairs with at least 2,900 counties: the highest, the lowest and the smallest absolute Spearman rho; "above" means strictly above the national median of that type.
