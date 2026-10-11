# Data sources

All retrievals 2026-10-11 from this machine. Raw files live under `data/raw/` (gitignored) and are re-created by `uv run python -m pipelines.run_all`. `data/manifests/raw_manifest.json` records URL, bytes, sha256 and retrieval time for every file. Honesty tags: OBSERVED = published by the source; DERIVED = computed here from observed data; SIMULATED = model output.

| id | Source | Used for | Licence (and where it was verified) | Key | Tag |
|---|---|---|---|---|---|
| places | CDC PLACES, county data, 2025 release, Socrata `swc5-untb` | 40 health measures x 3,144 counties, crude and age-adjusted, 95% limits | `PUBLIC_DOMAIN` (Socrata view JSON `licenseId`) | none | OBSERVED (model-based) |
| pep | Census Bureau Population Estimates Program, `co-est2025-alldata.csv` (vintage 2025) | county and state population denominators | US Government work; see terms note below | none | OBSERVED |
| pos | CMS Provider of Services file, Quality Improvement and Evaluation System (hospitals and other), Q2 2026 | hospital counts and beds with county FIPS | `https://www.usa.gov/government-works` (data.cms.gov catalog `data.json`, distribution `license`) | none | OBSERVED |
| nhsn | CDC NHSN Weekly Hospital Respiratory Data by jurisdiction, Socrata `ua7e-t2fy` | state weekly beds, occupied beds, ICU | `USGOV_WORKS` (Socrata view JSON `licenseId`) | none | OBSERVED |
| geo | Census Cartographic Boundary Files, 2024, counties, 20m (`cb_2024_us_county_20m.zip`) | county polygons | Census public geographic data; no licence text was fetched, see note | none | OBSERVED |

## 1. CDC PLACES (core)
- Dataset: PLACES: Local Data for Better Health, County Data 2025 release. Download `https://data.cdc.gov/api/views/swc5-untb/rows.csv?accessType=DOWNLOAD`, 53,396,904 bytes, 229,298 rows. Socrata `rowsUpdatedAt` is recorded in the manifest because the CSV response carries no Last-Modified.
- Attribution (Socrata metadata): Centers for Disease Control and Prevention, National Center for Chronic Disease Prevention and Health Promotion, Division of Population Health.
- Shape: 40 measures (12 health outcomes, 7 prevention, 4 risk behaviors, 7 disability, 3 health status, 7 health-related social needs). Each location-measure appears twice, `Data_Value_Type` = "Crude prevalence" and "Age-adjusted prevalence" (114,649 rows each). Every query filters on `Data_Value_Type`; crude and age-adjusted are stored as separate typed fields (`crude`, `age_adjusted`) and never combined.
- Locations: 3,145 `LocationID` values = 3,144 five-digit county FIPS + `59`, a national row labelled `StateAbbr` = "US" (excluded from county artifacts; used only as a national reconciliation target).
- Years: 35 measures are 2023 (28 core measures in 2,958 locations incl. the national row, 7 health-related social needs measures in 2,300 locations) and 5 are 2022 (TEETHLOST, SLEEP, COLON_SCREEN, DENTAL, MAMMOUSE; 3,145 locations incl. the national row). The release has no 2023 estimates for Pennsylvania and Kentucky (187 counties); those counties have the 2022 measures only. Absence is kept as `status = 2` (not published) and is not the same as suppression.
- Suppression: 66 rows (1 county: Loving County, TX, population 43; 33 measures x 2 types) have a null `Data_Value` and footnote "Estimates suppressed for population less than 50". They stay null everywhere, including in the EB outputs.
- Footnote `#` ("The estimates are based on 39 states and DC.") appears on 14 rows, the national value of the 7 social-needs measures (2 types). A national comparison for these measures is therefore made on the published-county subset only (see the national_rollup scope field).
- Model basis (verbatim from the dataset description): "This dataset contains model-based county estimates." Sources named there: BRFSS 2023 or 2022, Census Bureau 2023 county population estimates, ACS 2019-2023 or 2018-2022.
- Stated limitation (verbatim): "Because the small area model cannot detect effects due to local interventions, users are cautioned against using these estimates for program or policy evaluations." Both sentences ship in `meta.json.caveats` and are shown on the site.
- Population columns `TotalPopulation` and `TotalPop18plus` are constant per county (verified) and are what PLACES used as its denominator.

## 2. Census PEP county population
- `https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv`, 2,071,735 bytes, Last-Modified 2026-03-26. SUMLEV 050 rows = 3,144 counties (matches PLACES exactly); SUMLEV 040 rows = states, used for an exact state-sum check. FIPS = STATE + COUNTY.
- Use: denominators for beds per 1,000 (POPESTIMATE2025, closest to the Q2 2026 bed file) and a drift comparison with PLACES's population (stated by PLACES to come from the 2023 county estimate; compared with POPESTIMATE2023 of the 2025 vintage, so differences are vintage revision, not error).
- ACS is not used: the API requires a key.
- Terms: the Census API terms of service (about the API, not this static file) forbid using the data to identify individuals or entities and ask that data not be falsely represented as Census-endorsed. This pipeline reads a static CSV, aggregates to counties, and shows "Source: US Census Bureau Population Estimates Program" without endorsement claims. A Census public-domain statement page was not retrievable (the copyright page returned 404); treat licence as unverified beyond "US federal statistical product, no access restriction".

## 3. CMS Provider of Services (county-level beds): the county-beds decision
**Decision: county-level hospital beds ARE available in v1 and are published.** CMS Hospital General Information has no bed column and no county FIPS (verified earlier), but the Provider of Services (POS) file has both.
- File: `Hospital_and_other.DATA.Q2_2026.csv` (Q2 2026, modified 2026-07-16 per catalog), 30,195,693 bytes, 44,707 rows x 473 columns. URL is pinned in `pipelines/common.py`.
- Licence: the data.cms.gov catalog (`https://data.cms.gov/data.json`) lists `https://www.usa.gov/government-works` on the distribution. This comes from the catalog, not from a CMS reuse-policy page (not fetched).
- Fields used: `PRVDR_CTGRY_CD` ("01" = Hospital), `PGM_TRMNTN_CD` ("00" = active provider), `PRVDR_CTGRY_SBTYP_CD`, `STATE_CD`, `FIPS_STATE_CD` + `FIPS_CNTY_CD`, `BED_CNT`, `CRTFD_BED_CNT`, `PRVDR_NUM`, `FAC_NAME`, address fields (for duplicate checks).
- Data dictionary: the POS layout PDF (MAR23 edition, 733 pages) linked from the catalog. It is older than the Q2 2026 data, so code lists were spot-checked against the data. Verified definitions: `BED_CNT` = "Total number of beds in a provider, including those in non-participating or non-licensed areas"; `CRTFD_BED_CNT` = "Number of beds in Medicare and/or Medicaid certified areas within a facility".
- Choice: **`BED_CNT` is the headline** (physical total, 1,176,745 across all active hospital rows incl. foreign); `CRTFD_BED_CNT` is published alongside. Both are administrative certification counts, not staffed or available beds.
- Scope rules (every drop is in the ledger): active hospitals only; Canadian (`CN`) and Mexican (`MX`) facilities and US territories excluded; county FIPS missing or not in the 3,144-county set => beds stay in the state total as "unassigned to county", never silently dropped. Connecticut hospitals carry legacy county codes (09001-09015) while PLACES, PEP and the 2024 boundaries use the 9 planning regions (09110-09190): CT county-level beds are therefore not available (null, `beds_status` = 1), CT state totals are intact. One documented remap: 51515 (Bedford city) to 51019 (Bedford County, VA).
- Subtype groups (codes per the layout): general acute = 01 short term, 06 children's, 11 critical access, 28 rural emergency; specialty = 02 long term, 03 religious non-medical, 04 psychiatric, 05 rehabilitation, 07 distinct-part psychiatric, 20 transplant, 22-27 Medicaid-only types; null subtype = VA, military and other federal hospitals ("federal_unclassified").
- Known quirks recorded in the ledger: transplant-hospital rows (subtype 20) carry 0 beds, so they do not double count beds; 127 street addresses host more than one active CCN (80,455 beds), and a distinct-part unit's beds may also be inside its host's total, so a small overcount is possible and is a stated limitation.
- Beds are placed in the county where the hospital sits, not where patients live, so border and rural-referral counties look over- or under-supplied.

## 4. CDC NHSN weekly hospital respiratory data (state capacity)
- `https://data.cdc.gov/api/views/ua7e-t2fy/rows.csv?accessType=DOWNLOAD`, 24.6 MB, 21,574 rows, 322 columns, weeks 2020-08-08 to 2026-10-03. Pinned cutoff `NHSN_CUTOFF` = 2026-10-03 so re-runs are stable. `rowsUpdatedAt` is recorded in the manifest.
- Geography: national and state/territory only (no county). We keep the 50 states, DC and USA; Regions 1 to 10 and the territories AS, GU, MP, PR, VI are dropped and listed in `capacity_series.dropped_geographies`.
- Fields used: Number of Inpatient Beds, Inpatient Beds Occupied, ICU Beds, ICU Beds Occupied, Number Hospitals Reporting Number of Inpatient Beds. "Captured for Wednesday of the reporting week" per the column descriptions.
- Reporting regimes (dataset description): through 2024-04-30 a previous mandated period; 2024-05-01 to 2024-10-31 voluntary; from 2024-11-01 the current CMS-mandated period. Bed totals dip in the voluntary period (e.g. California 61,334 beds on 2024-04-27 vs 39,350 on 2024-10-26), so the series carries explicit break markers and must not be read as hospitals closing.
- NHSN covers acute care and critical access hospitals; POS covers all Medicare-certified hospital types. POS-to-NHSN ratios are published as a ratio, not forced to equal.
- HHS Protect (`g62h-syeh`) is the older, frozen series and is not used.

## 5. Census cartographic boundaries
- `https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_20m.zip`, 900,230 bytes, Last-Modified 2025-04-10. 3,222 features; 78 Puerto Rico municipios are dropped because PLACES does not cover them; the remaining 3,144 match PLACES/PEP county FIPS one to one (the vintage uses CT planning regions). Simplified and quantized by `pipelines/publish.py`; the manifest records vintage and URL.

## 6. Excluded
- County Health Rankings and Roadmaps: terms state all rights reserved and restrict non-personal use. Not fetched, not used.
- ACS API: needs a key.

## 7. Open items (unverified)
- Census and CMS reuse-policy pages were not read; licences above are those stated in source metadata.
- POS layout is the MAR23 edition.
- Federal hospital coverage in POS (VA and military rows exist) is not claimed complete.
