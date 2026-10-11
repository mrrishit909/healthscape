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
