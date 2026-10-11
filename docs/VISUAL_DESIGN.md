# Visual design: Healthscape ("The Geography of Wellbeing")

This document covers phases 14-16: reference research, three competing concepts with a scored
selection, and the experience blueprint. The motion bible (phase 17) is `MOTION_SYSTEM.md`.
Author: Creative Director (task P08-CD-001), 2026-10-11.

## Contents

0. [Binding inputs](#0-binding-inputs)
1. [Reference research (phase 14)](#1-reference-research-phase-14)
2. [Three concepts and the selection (phase 15)](#2-three-concepts-and-the-selection-phase-15)
3. [Experience blueprint (phase 16)](#3-experience-blueprint-phase-16)
4. [Signature interactions](#4-signature-interactions)
5. [Copy deck](#5-copy-deck)
6. [Placeholder bindings and data requests](#6-placeholder-bindings-and-data-requests)
7. [Hard rejection criteria](#7-hard-rejection-criteria)

---

## 0. Binding inputs

These are inputs to the design. The design does not choose them.

- **Shared language.** `design/reference-analysis.md`, `design/interaction-inventory.md`, `shared/design-tokens/tokens.css` and `design/fonts/DECISION.md` (workspace root). Fonts: Newsreader (display) and JetBrains Mono (everything else). The ghost-word state is opacity 0.55 plus a 12px blur (ENGINEERING_DECISIONS #10). The viewport class comes from one `matchMedia` source shared by CSS and JS (ED #39).
- **What other projects own** (`docs/DESIGN_AUDIT.md`, ED #14-#41, the P06 and P07 VISUAL_DESIGN docs). Evidence opened for this task, all placed on `design/sketches/distinctness-sheet.png`:
  - P01 `artifacts/evidence/stage-b3/1440x900/06-futures-a-busier.png` (real frame)
  - P02 `artifacts/evidence/stage-a/1440x900/00-s00-t1250.png` (real frame)
  - P03 `artifacts/evidence/stage-a/1440x900/01-s00-t4600-end.png` (real frame)
  - P04 `artifacts/evidence/stage-a/1440x900/01-s00-t4600-end.png` (real frame; earlier sheets used its sketch)
  - P05 `artifacts/evidence/stage-a/1440x900/01-s00-t4600-end.png` (real frame; earlier sheets used its sketch)
  - P06 `design/sketches/lens-s00-d.png` and P07 `design/sketches/dock-s00-d.png` (sketches; neither project has build frames yet, and the sheet labels them SKETCH)

  What each project owns:
  - **P01**: an oversized stroked hairline ring with nodes on its circumference, chords, a stepping horizon dial, a rising spectral horizon arc; light-blue structure with travelling orange.
  - **P02**: rectilinear depth walls; a small smooth Electric glow orb that contracts to a marker and grows back.
  - **P03**: a Solar orb resolving into a sphere of square lat-long cells with a limb; equal-area unwrap; a vertical core of yearly strata.
  - **P04**: a filled, area-true 24-petal rose with black spokes and radial band fills.
  - **P05**: a giant disc of luminous grains on a golden-angle lattice, rank-seeded territories with seams; ED #41: territories that read as a circle-pack chart fail.
  - **P06**: the Lens: a giant unstroked circle over horizontal telemetry traces, time magnified inside.
  - **P07**: the Cross-Dock: an area-true disc cut by a horizontal seam of no light, vertical lit bars per site, unfolding into an Albers map with ribbons.
- **The plan's P08 geometry is withdrawn.** MASTER_PLAN's "concentric population rings (counties as points in radial bands by indicator) that settle onto the county map" collides with P01 (ring) and P05 (radial population field of points). It was rendered from the real data to confirm (concept C, `rings-s00-d.png`) and is discarded.
- **Accent pair (cross-project review, 2026-10-11).** From P04 onward each site sets its own pair, never the P01-P03 default `#58B8E1` / `#FF4C25`. **P08's pair is Violet `#690DE2` (fill only, 2.76:1 on black) with its derived lavender data ramp, and Aqua `#66DBC8` (12.53:1) for DERIVED (smoothed) values.** `#58B8E1` is never a P08 data mark; it appears only as the shared DERIVED chip text from the tokens. `#FF4C25` appears only as the shared SIMULATED chip text.
- **Composition watch (cross-project review).** P04, P05 and P07 each open on a frame-filling disc with a two-line headline at the lower left. P08 must not repeat that composition: its headline sits **top-left above the disc's left arc**, the disc enters from the right and is cropped at the top and bottom, and the lower left holds a mono **ledger of absence** instead of the headline (section 3.3, rejection criterion 22).
- **Artifacts built** at `f655af9` ("Build status: data passed") after this design was drafted: GHLTH's estimate file is 64 KB gz (hence DR-3), `counties.json` 103 KB gz, `capacity_model.defaults` = c 93, LOS 5.0 days, occupancy 0.75, surge 1.0, presets p25/p50/p75/p90/system.
- **Contracts read on 2026-10-11** from commit `71ea11d` ("Contracts: problem, sources, data contracts and JSON Schemas for the Healthscape artifacts"): `docs/DATA_CONTRACTS.md`, `docs/PROBLEM.md`, `docs/DATA_SOURCES.md`, 13 schemas in `data/contracts/`. Artifacts were not yet built, so section 6 binds to schema field names. Every number in this document is either a field placeholder `{{...}}` or a measurement I made (below), and every measured number must be re-bound to `facts.json` before copy is final.
- **Data measured on 2026-10-11** (PLACES Socrata `swc5-untb`, SoQL, keyless; script `design/sketches/render_sketches.py`, summary `design/sketches/sketch_summary.json`):
  - **3,144 counties** in the 50 states and DC (all present for the five 2022 biennial measures). Connecticut appears as its 9 planning regions (`09110` to `09190`).
  - **262,083,034 adults** (`TotalPop18plus` summed over one row per county).
  - **2023 measures (35 of 40): 2,957 counties in the release** (for GHLTH: 2,956 with values and 1 suppressed; `measures[].n_published` = 2,956, confirmed against the built artifacts at `f655af9`). Kentucky and Pennsylvania (187 counties, **13,841,937 adults, 5.28%**) are not in this release for those measures. `estimate.status = 2`.
  - **Health-related social needs (7 measures): 2,299 counties, 39 states and DC.** 845 counties (**76,483,777 adults, 29.2%**) in CO, FL, KY, OR, PA, SD, TN, TX, VT, WA, WY are not in the release.
  - **Suppression: one county.** Loving County, TX (43 people, 30 adults), footnote "Estimates suppressed for population less than 50", 66 rows (33 measures x 2 types). `estimate.status = 1`.
  - **Hero measure GHLTH** ("fair or poor self-rated health"), crude: 2,956 values, 11.0% to 42.7%, median 21.3%; 95% interval width median 7.0 points, max 11.9.
  - **Why KY and PA are absent is not stated in the dataset.** cdc.gov pages returned 403 to every request from this machine (section 1). The site says "not in this release" and nothing more unless DR-11 supplies CDC's own sentence.
- **Honesty rules from the data and the brief** (binding on every view):
  1. **Model-based, every time.** Every PLACES number carries the chip `OBSERVED · MODEL-BASED ESTIMATE · CDC PLACES` and the caveat `meta.caveats.places_model_based` is on screen in S00 and in every scene footer from S01 on. `meta.caveats.places_no_evaluation` ("users are cautioned against using these estimates for program or policy evaluations", verbatim) is in S02 card 1, S07 and S08.
  2. **Crude and age-adjusted never meet.** One global `TYPE` switch; the type's name is printed on the disc caption, the chip and the inspector. No view, legend, correlation, difference or tooltip mixes the two. Switching type is a cut, never a tween (MOTION_SYSTEM 5.6), because a tween would read as change. Counts of people (PEOPLE weighting) use CRUDE only; AGE-ADJUSTED is disabled in PEOPLE weighting with the reason on screen.
  3. **Three kinds of absence, three looks, never filled.** `status 2` not in this release: black cell with a sparse 45 deg white hatch at 22%. `status 1` suppressed: black cell with a cross-hatch at 45%. `wide_ci` (DERIVED instability): the value's fill, with a fine -45 deg black hatch over it. Nothing is ever imputed, interpolated, smoothed into, or coloured from a neighbour. EB values are null wherever raw values are null (contract), and are drawn as absent there too.
  4. **Smoothed beside raw, never instead.** EB-smoothed values are DERIVED, drawn only in the Aqua colourway, and the inspector always shows raw value, interval, smoothed value and shrinkage side by side.
  5. **Not causal.** Wherever two measures appear together, `correlations.not_causal` and `correlations.model_inputs_caveat` are on screen, verbatim.
  6. **Capacity is SIMULATED and impersonal.** The Erlang-C queue is a teaching model of a generic hospital of c beds. `capacity_model.no_individual_advice` is on screen, verbatim, with every queue number. It never names a real hospital and never implies county-level occupancy (NHSN is state level only).
  7. **Attribution on screen.** `meta.sources[].attribution` for PLACES, Census PEP, CMS POS and NHSN in the footer of every scene from S01 on (short form) and in full in S02 card 4, S07 and S08.
- **Sketches** (original, rendered from the real PLACES rows; scripts in `design/sketches/`):
  - `tissue-s00-d.png`, `tissue-s00-m.png`: the S00 end state (PEOPLE weighting, GHLTH crude), D and M
  - `tissue-s03b-d.png`: PLACES weighting, GHLTH age-adjusted (S03b) uncropped; `tissue-s03b-g2-d.png`: the same at the binding G2 crop
  - `p03-p08-pair.png`: the P03 watch-item check, colour and greyscale
  - `tissue-s04-smoothed-d.png`: the Aqua DERIVED colourway (S04)
  - `thread-s00-d.png`: discarded concept B; `rings-s00-d.png`: discarded concept C (the plan's rings)
  - `distinctness-sheet.png`: the contact-scale comparison, colour and greyscale (section 2)
  - Sketch-grade limits (stated, not hidden): the raster layout solver leaves county area errors of 13.6% (equal-area) and 22% (PEOPLE warp) of the disc misallocated, and the PEOPLE warp's radial re-normalisation leaves sawtooth edges. The build layout must be exact (DR-1). The sketches judge the *look*; they are not data products.
- **What we take from the reference** (principles only, never assets or copy): black stages lit by one luminous form, oversized serif statements revealed word by word through blur, uppercase mono for UI and body, 100dvh sticky stages in long tracks, threshold-stepped 1.2s settles, 4-segment story cards, an argument card stack, the square blur bottom nav with a mobile current-section pill, and a closing that echoes the opening. We do **not** take its ring dial: our circle has no outline, no marks on its circumference, and never rotates.

### The Tissue: encoding (binding)

The giant circular element is **the Tissue**: the United States as one living disc of 3,144 county cells, seen as a section under transmitted light. Geography is kept as neighbourhood (each county sits beside its real neighbours, states emerge as organic territories), the outline is a circle, and the light that comes through each cell is that county's estimate.

| Aspect | Rule |
|---|---|
| **Cells** | One cell per county, in `counties.json` order (FIPS). Cells tile the disc with no gaps other than seams. Each cell is a simple polygon with shared vertices (DR-1) |
| **Two weightings, one topology** | **PLACES**: every county has equal area (`π R² / 3,144`); the layout is a flat centroidal tessellation seeded from Albers positions, so states are organic unions of their counties, never convex polygons. **PEOPLE**: the same vertices warped by a no-flux diffusion cartogram inside the circle so that cell area ∝ `counties.pop18_places` (adults). Because PEOPLE is a warp of PLACES, the two share vertex count and order and the transition is a vertex-wise interpolation (interaction 3) |
| **Area scale** | PEOPLE: adults per px² is constant per viewport, set at G0: D `k` = 262,083,034 / (π 640²) = 203.7 adults/px²; T (R 620) 217.0; M (R 520) 308.5. Camera moves scale R; `k` never changes within a state. PLACES: one county = π R² / 3,144 px² (G0 D: 409 px², about a 20px cell) |
| **Light** | A cell's colour is its value's position in that measure and type's national distribution (`measures[].distribution.<type>.deciles`), mapped continuously onto the 7-stop ramp (Colour semantics). Luminance rises with the value. The ramp never encodes polarity ("good" or "bad"): `measures[].polarity` changes only the caption (`BRIGHTER = MORE ADULTS REPORT {{label}}`) |
| **Volume** | Each cell is lit from within: full value at the cell's interior, falling 20% toward state seams over 10px (D), so territories read as lit tissue, not flat swatches. A lamp gradient (light source up-left at 38% / 36% of the disc box, falloff to 68% at the far rim) makes the disc read as one luminous body. **Rim bloom** (S00 and S08 only): the disc blurred 24px at 22% under itself |
| **County seams** | **A dip in light, never a line.** Where two counties meet, light drops 14% across 1px (D), 1px (T), 0.75px (M). Never black, never a stroke. Adjacent counties with similar values merge visually, by design |
| **State seams** | **An absence of light.** 2px (D/T), 1.5px (M) of black where two states meet, so states read as veins in the tissue. Not drawn lines: no colour, no antialiased stroke over the cells, computed as gaps in the mesh |
| **Absence** | `status 2` (not in this release): no light; a sparse 45 deg white hatch at 22% (1.1px at 7px pitch). `status 1` (suppressed): no light; a 45 deg and -45 deg cross-hatch at 45% (1.1px at 6px). `wide_ci` true: the cell keeps its light, overlaid by a -45 deg black hatch at 65% (1.4px at 4px) that dims it to about 55%. Each is named in the ledger of absence (section 3.3) with its count |
| **Unit and caption** | Every disc view prints `{{measure.label}} · {{TYPE}} · {{year}} BRFSS · PLACES 2025` and `AREA = ADULTS` or `AREA = ONE COUNTY EACH`, plus the legend: 7 swatches (never a gradient bar) with the decile values at stops 1, 4 and 7 |
| **Labels** | State abbreviations in 11px mono at the state territory's pole of inaccessibility (DR-1), 70% white with a 4px black paint-order stroke; on M only states whose territory is at least 44px wide are labelled. Counties are named only by hover, tap or search (interaction 9) |
| **Never** | An outline or stroke around the disc; rings, concentric bands or guide circles; ticks or marks on the circumference; nodes, dots, grains or points as marks; chords; radial lines, wedges, petals or spokes; rotation or angular encoding; a sweep; square cells or any two-direction grid; sphere shading, a limb or a terminator; a smooth glow disc; vertical or horizontal bars; a horizontal cut; convex power-diagram territories (the Voronoi-treemap look); round bubble cells (the circle-pack look); a basemap, coastline, lakes or real county boundaries drawn inside the disc; a gradient legend bar |

**Why a circle, and why tissue.** Health is not a property of a map; it is a property of the people living in each place. A disc of cells is the oldest picture of a living thing seen whole (references 12, 13), and a nation drawn as one body of many is the oldest picture of a polity (reference 14). The circle refuses the map's familiar silhouette, so the reader cannot fall back on "the South is dark" from habit; they have to read the light. And the disc's area is a real quantity: in PEOPLE it is every adult in the release frame, so the Kentucky and Pennsylvania hole is exactly as large as the 13.8 million adults the 2023 measures leave out.

**The map.** There is no conventional map in the experience. The Tissue *is* the geography. A plain Albers county map exists only as the text-alternative data view (`→ DATA TABLE AND FLAT MAP`) and in THE SLIDE's search results as a 160px locator, never as a scene. This is a deliberate departure from MASTER_PLAN's "settling onto the county map" (P05 flies its disc to a plane and P07 unfolds its disc into an Albers map; a third disc-to-map transition would collide at the motion level).

### Colour semantics (project 08 rule set)

| Role | Values | Contrast on `#000` | Rule |
|---|---|---|---|
| **Violet ramp: published estimates (OBSERVED, model-based)**, stops 1-7 | `#7A3BEE` `#8F5BF3` `#A47CF6` `#BA9DF9` `#CFBFFB` `#E5DFFD` `#FFFFFF` | 3.69 · 4.96 · 6.79 · 9.28 · 12.50 · 16.31 · 21.00 | Every stop clears 3:1 for graphics. Cell fills only. Text uses stops 3-7 only |
| **Aqua ramp: EB-smoothed (DERIVED)**, stops 1-7 | `#267267` `#2F897B` `#39A293` `#45BFAD` `#66DBC8` `#BFECE3` `#FFFFFF` | 3.69 · 4.99 · 6.76 · 9.31 · 12.53 · 16.32 · 21.00 | **Luminance-matched to the violet ramp stop for stop**, so switching RAW to SMOOTHED changes hue, never apparent value: only the shrinkage moves light |
| Violet `#690DE2` | fill only | 2.76 | Active control blocks, the violet story card, white text on it (7.62:1). Never a line, text or data mark |
| Aqua `#66DBC8` | text, readouts | 12.53 | DERIVED readouts (smoothed values, shrinkage, ranks, correlations) |
| Not in release | white 45 deg hatch at 22% on black | n/a | `status 2` |
| Suppressed | white cross-hatch at 45% on black | n/a | `status 1` |
| Wide interval | -45 deg black hatch at 65% over the fill | n/a | `wide_ci` |
| SIMULATED (capacity queue) | lit bed cells in violet ramp stop 6 `#E5DFFD`; the scenario's added load as stop 6 with a 45 deg violet hatch; waiting as hollow squares with a dashed white edge, in a straight row beside the Ward | 16.31 | Chip text uses `--tag-simulated` from the tokens. No orange data marks on P08 |
| Status | `--state-warning` `#FFB547` for `UNSTABLE QUEUE (ρ ≥ 1)`; `--state-error` for load errors | ≥ 7 | Words only |
| Text | `#fff`; `rgba(255,255,255,.5)` at 13px and up | 21 / 10.4 | Ramp colours are never body text except as stated |

- **Why violet reads as "estimate", not "synthetic".** The shared tokens use a lighter violet `#B48CFF` for the SYNTHETIC tag, and P07 used violet for invented structure. On P08 nothing is synthetic, the SYNTHETIC chip never appears, `#B48CFF` is not a ramp stop, and every violet mark sits beside an OBSERVED · MODEL-BASED chip. Rejection criterion 7 enforces the chip.
- **Against P02's Electric family.** P02 is a small, smooth blue-violet glow centred low in the frame. The Tissue is giant, cropped right, hard-edged, cellular and violet-to-white with no blue stop; the sheet confirms they separate in colour and in greyscale.
- **Colour-vision deficiency.** Both ramps are monotonic in luminance (3.69 to 21), so value survives greyscale and every CVD type; RAW vs SMOOTHED is also stated in words on the caption and chip, never by hue alone.

### Uncertainty and honesty grammar

| Kind | Tag (chip text from the artifact `tags`) | Visual |
|---|---|---|
| PLACES value, low, high | OBSERVED (model-based estimate) | Violet ramp; interval in the inspector as `{{low}}-{{high}} (95%)` and as the **interval bar** (a 1px white line with the value as a 6px square, inside the inspector only) |
| Status 1 / 2 | OBSERVED (the source's own flag) | Cross-hatch / sparse hatch; words in the ledger and inspector |
| `wide_ci`, `pop_class` | DERIVED (our documented thresholds, `meta.thresholds`) | -45 deg hatch; inspector line `WIDE INTERVAL: {{width}} PTS, {{factor}}x THE MEDIAN` |
| EB smoothed, shrinkage, posterior sd, rank | DERIVED | Aqua ramp and aqua readouts; `meta.caveats.second_smoothing` always beside them |
| Populations (PLACES, PEP) | OBSERVED | Area in PEOPLE; numbers in the inspector |
| Beds (POS), NHSN occupancy | OBSERVED | S06 light and ledger; `beds_status 1` (CT) as sparse hatch with `NOT ASSIGNABLE TO A COUNTY` |
| State roll-ups | DERIVED | S06 and THE SLIDE; coverage always printed; `rollup.age_adjusted_wmean` carries `rollup_note` verbatim |
| Correlations | DERIVED | S05; rho, n, `not_causal`, `model_inputs_caveat` |
| Erlang-C queue | SIMULATED | S06 G4; `no_individual_advice`, `limitations`, `scale_note` |
| PREDICTED, SYNTHETIC | Never | Nothing on this site is a forecast or invented |

Every visual carries one chip: 13px mono, 8px padding, `#ffffff1a` background, the text in the tag's token colour. The chip text comes from the artifact's `tags`, never from this document.

**The footer is on every scene from S01 on** (12px mono, 50% white): `CDC PLACES 2025 · CENSUS PEP V2025 · CMS POS Q2 2026 · CDC NHSN`, the PLACES model-based caveat (short form from `meta.caveats.places_model_based`), and `NOT MEDICAL ADVICE`. The full attributions (`meta.sources[].attribution`) are in S02 card 4, S07 answer 7 and S08.

---

## 1. Reference research (phase 14)

Each reference was verified on 2026-10-11 by one of these methods:

- **C:** `curl -L` (desktop UA) returned HTTP 200, and the page title was read (quoted).
- **R:** the orchestrator's captured reference walk (`design/reference/`).
- **F:** a fact read from a file in this repository or from a live SoQL query (stated).

**The Motion column describes, it does not observe.** Unless the row is marked R, I did not watch motion in a browser for this task, and the design does not claim it as an observed interaction.

Excluded after checking (not cited as verified):

| URL | Result |
|---|---|
| https://www.cdc.gov/places/index.html | HTTP 403 to curl |
| https://www.cdc.gov/places/methodology/index.html | HTTP 403 to curl; WebFetch then failed (session limit). The methodology wording on correlated measures is therefore **not** quoted; the site uses the data agent's `correlations.model_inputs_caveat` (DR-8) |
| https://www.cdc.gov/places/faqs/index.html | HTTP 403 |
| https://www.cdc.gov/brfss/annual_data/annual_2023.html | HTTP 403 to curl; WebFetch failed. Hence no reason is given on screen for KY and PA (DR-11) |

| # | Reference (URL) | Verified | Technique | Motion (described, not observed, unless R) | Strength for us | Implementation direction | Originality strategy |
|---|---|---|---|---|---|---|---|
| 1 | Blink Capital, https://blink.capital/ | R | 100dvh sticky stages, story cards, chat stack, blur bottom nav, one luminous form | Observed: 1.2s `cubic-bezier(.33,1,.68,1)` stepped settles, word blur reveal, instant nav jumps | The mandatory grammar | Principles only, through the shared shell and tokens | Our luminous form is a cellular disc lit from within; no ring, no dial, no rotation, no outline |
| 2 | CDC PLACES County Data 2025, https://data.cdc.gov/500-Cities-Places/PLACES-Local-Data-for-Better-Health-County-Data-20/swc5-untb | C ("PLACES: Local Data for Better Health, County Data, 2025 release \| Data \| Centers for Disease Control and Prevention") + F (SoQL counts) | Model-based county estimates, crude and age-adjusted, footnotes | n/a | The core data and its caveat, quoted from the dataset description | Every disc view; S02 cards 1-3 | The absences in the release become geometry: a real hole in the disc |
| 3 | Census PEP county totals, https://www.census.gov/data/tables/time-series/demo/popest/2020s-counties-total.html | C ("County Population Totals and Components of Change: 2020-2025") | Population estimates | n/a | Denominators and the drift check | S02 card 4 ledger; THE SLIDE inspector | Population drift shown as a vintage revision, not error |
| 4 | Census Cartographic Boundary Files, https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html | C ("Cartographic Boundary Files") | County boundaries | n/a | Neighbourhood graph for the layout seed | DR-1 input only; never drawn as a basemap | The boundaries shape the tissue's adjacency, not its outline |
| 5 | Federal Register, Change to County-Equivalents in the State of Connecticut, https://www.federalregister.gov/documents/2022/06/06/2022-12063/change-to-county-equivalents-in-the-state-of-connecticut | C ("Federal Register :: Change to County-Equivalents in the State of Connecticut") | The 9 planning regions | n/a | Why CT beds are not assignable (POS legacy codes) | S06 CT hatch and inspector line | A join failure shown, not hidden |
| 6 | CDC NHSN Weekly Hospital Respiratory Data, https://data.cdc.gov/Public-Health-Surveillance/Weekly-Hospital-Respiratory-Data-HRD-Metrics-by-Ju/ua7e-t2fy | C ("Weekly Hospital Respiratory Data (HRD) Metrics by Jurisdiction, National Healthcare Safety Network (NHSN) \| Data \| ...") | State weekly beds and occupancy, reporting regimes | n/a | Baseline occupancy and the 2024 series breaks | S06 week strip with break marks | Breaks drawn as gaps, never bridged |
| 7 | Wikipedia, "Small area estimation", https://en.wikipedia.org/wiki/Small_area_estimation | C ("Small area estimation - Wikipedia") | Borrowing strength across areas | n/a | Plain-language framing of "model-based" | S02 card 1 copy | n/a |
| 8 | Wikipedia, "Multilevel regression with poststratification", https://en.wikipedia.org/wiki/Multilevel_regression_with_poststratification | C ("Multilevel regression with poststratification - Wikipedia") | The PLACES model family | n/a | S07 answer 1 | Copy only | n/a |
| 9 | Wikipedia, "Age adjustment", https://en.wikipedia.org/wiki/Age_adjustment | C ("Age adjustment - Wikipedia") | Direct standardisation | n/a | Why the two percents differ | S02 card 2; interaction 4 | The type switch is a cut with its name, never a tween |
| 10 | Wikipedia, "Empirical Bayes method", https://en.wikipedia.org/wiki/Empirical_Bayes_method | C ("Empirical Bayes method - Wikipedia") | Shrinkage toward a prior | n/a | S04's mechanism | Aqua colourway; shrinkage readouts | The pull is shown as light moving, in its own hue |
| 11 | Wikipedia, "Confidence interval", https://en.wikipedia.org/wiki/Confidence_interval | C ("Confidence interval - Wikipedia") | 95% limits | n/a | Interval bar in the inspector | Inspector | n/a |
| 12 | Wikipedia, "Histology", https://en.wikipedia.org/wiki/Histology | C ("Histology - Wikipedia") | Tissue sections, stained and lit | n/a | The visual metaphor: a section of a living body | The Tissue's cell-within-territory look | Cells are counties, stains are estimates |
| 13 | Wikipedia, "Bright-field microscopy", https://en.wikipedia.org/wiki/Bright-field_microscopy | C ("Bright-field microscopy - Wikipedia") | Transmitted light through a specimen | n/a | "Light comes from one luminous form": the light passes through the cells | The lamp gradient and per-cell volume | Light is the estimate passing through each place |
| 14 | Wikipedia, "Leviathan (Hobbes book)", https://en.wikipedia.org/wiki/Leviathan_(Hobbes_book) | C ("Leviathan (Hobbes book) - Wikipedia") | The frontispiece: one body made of many people | n/a | The "one body of many" idea | S01 statement framing only | No figure, no body image: a disc of places |
| 15 | Wikipedia, "Cleavage (embryo)", https://en.wikipedia.org/wiki/Cleavage_(embryo) | C ("Cleavage (embryo) - Wikipedia") | One cell dividing into many | Division (described) | The S00 opening: one disc divides into states, then counties | Interaction 1 | Division is hierarchical and real: regions, states, counties |
| 16 | Wikipedia, "Craquelure", https://en.wikipedia.org/wiki/Craquelure | C ("Craquelure - Wikipedia") | Fine networks of cracks | Cracks spreading (described) | How the seams open in S00 | MOTION_SYSTEM 5.1 | Cracks are the real state and county seams |
| 17 | Wikipedia, "Stained glass", https://en.wikipedia.org/wiki/Stained_glass | C ("Stained glass - Wikipedia") | Light through coloured pieces with lead between | n/a | Volume and seam vocabulary | **Partly anti-reference:** no lead lines; county seams are light dips, state seams are absences | Seams carry no colour and no stroke |
| 18 | Wikipedia, "Cartogram", https://en.wikipedia.org/wiki/Cartogram | C ("Cartogram - Wikipedia") | Area resized by a variable, diffusion method | n/a | PEOPLE weighting | DR-1 diffusion warp inside the circle | The cartogram's outline is a circle, and it morphs to equal area and back |
| 19 | Wikipedia, "Power diagram", https://en.wikipedia.org/wiki/Power_diagram | C ("Power diagram - Wikipedia") | Weighted Voronoi | n/a | Rendered and rejected for PEOPLE (section 2) | Rejection criterion 2 (bubbles, convex territories) | n/a |
| 20 | Wikipedia, "Treemapping", https://en.wikipedia.org/wiki/Treemapping | C ("Treemapping - Wikipedia") | Voronoi treemaps among others | n/a | **Anti-reference** | Rejection criterion 2 | Territories are organic unions, never solved as convex cells |
| 21 | Kcnarf, d3-voronoi-treemap, https://github.com/Kcnarf/d3-voronoi-treemap | C ("GitHub - Kcnarf/d3-voronoi-treemap: D3 plugin which computes a treemap based on a Voronoi tesselation · GitHub") | The library form of reference 20 | n/a | **Anti-reference: the chart-library look** | Rejection criterion 21 | Our hierarchical render (rejected) looked exactly like this |
| 22 | Wikipedia, "Choropleth map", https://en.wikipedia.org/wiki/Choropleth_map | C ("Choropleth map - Wikipedia") | Area shaded by value | n/a | **Anti-reference: the standard health dashboard map** | Rejection criterion 1 | No US silhouette, no basemap, no gradient legend, no zoom controls |
| 23 | Wikipedia, "Hilbert curve", https://en.wikipedia.org/wiki/Hilbert_curve | C ("Hilbert curve - Wikipedia") | Locality-preserving order | n/a | Concept B | Rendered and discarded | n/a |
| 24 | Wikipedia, "Ecological fallacy", https://en.wikipedia.org/wiki/Ecological_fallacy | C ("Ecological fallacy - Wikipedia") | County patterns are not personal facts | n/a | S05 and S07 copy | `meta.caveats.ecological` on S05 | n/a |
| 25 | Wikipedia, "Correlation does not imply causation", https://en.wikipedia.org/wiki/Correlation_does_not_imply_causation | C ("Correlation does not imply causation - Wikipedia") | n/a | n/a | S05 guard rail | `not_causal` verbatim | n/a |
| 26 | Wikipedia, "M/M/c queue", https://en.wikipedia.org/wiki/M/M/c_queue | C ("M/M/c queue - Wikipedia") | Erlang-C waiting probability | n/a | S06 queue | Browser port with parity vectors | Beds as cells of a smaller disc, never a gauge |
| 27 | Wikipedia, "Erlang (unit)", https://en.wikipedia.org/wiki/Erlang_(unit) | C ("Erlang (unit) - Wikipedia") | Offered load | n/a | The queue's load readout | `OFFERED LOAD {{a}} ERLANGS` | n/a |
| 28 | Wikipedia, "Queueing theory", https://en.wikipedia.org/wiki/Queueing_theory | C ("Queueing theory - Wikipedia") | Little's law | n/a | S07 answer 6 | Copy | n/a |
| 29 | MDN, WebGL2RenderingContext, https://developer.mozilla.org/en-US/docs/Web/API/WebGL2RenderingContext | C ("WebGL2RenderingContext - Web APIs \| MDN") | One mesh, vertex blend | n/a | Renderer for 3,144 cells with two layouts | MOTION_SYSTEM 9.1 (precedent ED #19, #24) | n/a |
| 30 | Lenis, https://lenis.darkroom.engineering/ | C ("Lenis – Smooth Scroll") | Normalised smooth scroll | Inertial scroll | The shared shell's progress loop | n/a | n/a |
| 31 | Igloo Inc (Awwwards SOTD), https://www.awwwards.com/sites/igloo-inc | C ("Igloo Inc - Awwwards SOTD") | A cinematic intro that hands off to scroll | Described | Intro pacing | The 4.6s skippable division whose end state is S01's start | Division of a body, not a camera flight |
| 32 | `design/sketches/sketch_summary.json` and live SoQL | F | Coverage, suppression and range facts | n/a | Every measured number in section 0 | DR-6 moves them into `facts.json` | n/a |

---

## 2. Three concepts and the selection (phase 15)

All three use the shared family: black stages, Newsreader statements, mono UI, sticky stages in tracks, story cards and an argument stack, the bottom blur nav and a closing echo. What differs is the metaphor, the giant circular composition, the scene composition and the closing.

**The distinctness constraint I designed against:**

| Project | Owns (do not touch) |
|---|---|
| P01 | Stroked ring with nodes and chords; horizon dial; rising horizon arc; light-blue structure with travelling orange |
| P02 | Rectilinear walls; smooth Electric glow orb |
| P03 | Solar orb to a sphere of square cells with a limb; unwrap; vertical strata core |
| P04 | Filled area-true petal rose, spokes, radial fills |
| P05 | Disc of grains on a golden-angle lattice; territories with seams; coalesce and burst; disc-to-plane flight |
| P06 | Unstroked lens over horizontal traces |
| P07 | Disc cut by a horizontal seam; vertical lit bars; unfold into an Albers map with ribbons |

What is left: a circular boundary filled with **irregular, non-radial, non-rectilinear** structure, whose marks are areas (not points, bars or strokes), and whose motion is neither rotation, radial fill, flight to a plane nor unfolding. The test applied to every tile: would a stranger reach for ring, dot, orb, globe, petal, wedge, grain, bar, lens, arc, bubble chart or treemap?

**Development iterations rendered from real data and discarded** (PNGs and scripts kept as evidence):

1. **Flat power-diagram PEOPLE layout** (first render of concept A): large counties became near-round many-sided cells among tiny ones. At contact scale it read as **soap bubbles: a circle-pack chart** (ED #41's failure mode).
2. **Hierarchical power diagram** (states solved first, counties inside): states became convex polygons with straight edges. It read as a **soccer ball, the d3-voronoi-treemap look** (references 20-21): the chart-library tell.
3. **Kept:** a **flat, geography-seeded equal-area tessellation** (PLACES), where states emerge as organic unions of counties, and PEOPLE as a **diffusion-cartogram warp** of the same vertices. The warp keeps shapes continuous: big counties stretch into marbled lobes, rural ones thin into veins. It reads as tissue or marbled agate, not as any chart.

### Concept A: "The Tissue"

- **Philosophy.** Health has an address. Draw the country as one living disc of 3,144 county cells under transmitted light; the light through each cell is its estimate. Weigh it by people and the cities swell; weigh it by places and every county counts once. Where the release has nothing, the disc has nothing.
- **Signature geometry.** The Tissue (section 0): one topology, two weightings, light as value, three visible kinds of absence. Companion: **the Ward**, a smaller disc of c equal bed cells for the SIMULATED queue (S06), drawn in the same cellular grammar.
- **Accent use.** Violet ramp for published estimates; Aqua ramp (luminance-matched) for DERIVED smoothing; violet `#690DE2` control blocks; no orange marks.
- **Layout.** Headline top-left above the left arc; disc right, cropped top and bottom at G0; mono ledger of absence lower-left. Scene states keep the disc cropped on D (section 3.3).
- **3D/2D strategy.** Raw WebGL2: one triangulated mesh, two vertex layouts blended in the vertex shader, a value/status texture; Canvas2D fallback. DOM for all text.
- **Hero concept.** One undivided disc of light divides: four regions, then 51 states, then 3,144 counties; each cell takes its light; Kentucky and Pennsylvania stay dark. "Health has an address."
- **Nav labels.** ADDRESS · ESTIMATES · PEOPLE · PLACES · SMALL PLACES · TOGETHER · BEDS · EVIDENCE · THE SLIDE
- **Motion character.** Cells never travel; they divide, fuse, reweigh (vertices flow) and relight (colour steps). Nothing rotates, nothing sweeps, nothing flies off the disc.
- **Responsive approach.** D: disc right, cropped. T: disc lower right, left arc visible. M: disc low, its top arc visible under the headline; the bottom cropped behind the MENU pill.

### Concept B: "The Thread" (rendered, discarded)

- **Philosophy.** Every county on one luminous thread, in a locality-preserving (Hilbert) order, wound into a disc; each county's run of thread ∝ its adults; brightness = estimate.
- **Hero concept.** A single thread drawing itself into a disc.
- **Strength.** Unique silhouette; a single path is a strong motion object.
- **Weaknesses (measured on `thread-s00-d.png`).** The clipped Hilbert path reads as a maze, QR code or pixel mosaic; it has a two-direction grid (P03's square cells, in spirit); geography is unreadable (neighbouring states fold apart); absence becomes jagged rectangular holes.

### Concept C: "The Settling Rings" (the plan's geometry, rendered, discarded)

- **Philosophy.** Counties as points placed in radial bands by indicator value, settling onto the county map.
- **Weaknesses (measured on `rings-s00-d.png`).** Concentric rings of dots: P01's ring and P05's radial grain field at once. Settling onto a map collides with P05's flight and P07's unfold. Point marks make suppressed and missing counties nearly invisible.

### Scores (1 = poor, 5 = excellent)

| Criterion | A The Tissue | B The Thread | C The Settling Rings |
|---|---|---|---|
| Fidelity to the reference language (one luminous form, statements, cards, stack, stepped settles, closing echo) | 5 | 3 | 3 |
| Analytical clarity (measure, type, weighting, smoothing, absence, correlation, capacity all legible) | 5 | 2 | 3 |
| **Distinct from P01-P07**, checked on the contact sheet with real frames, colour and greyscale | 5 | 3 | 1 |
| **Never reads as a standard choropleth dashboard or chart library** | 4 | 3 | 2 |
| Own accent pair, not the default and not P02's Electric | 5 | 5 | 4 |
| Feasibility on static Pages (Lighthouse 90+, 60fps D / 30fps M) | 4 | 5 | 5 |
| Data honesty (area = adults exactly, absences visible and never filled, types never mixed) | 5 | 3 | 2 |
| Mobile quality | 4 | 3 | 3 |
| Memorability | 5 | 4 | 2 |
| **Total (of 45)** | **42** | **31** | **25** |

![Distinctness sheet](../design/sketches/distinctness-sheet.png)

**Why A gets 5 for distinctness** (sheet rows 1-3, 200px-tall tiles):

1. **Not P01.** P01 is a thin hollow stroked ring. A is a filled disc with no stroke and no hollow.
2. **Not P02.** P02 is a small smooth blue glow, centred low. A is giant, hard-edged, cellular, violet-to-white, cropped right.
3. **Not P03.** P03 is a sphere with a lat-long grid of equal square cells, limb shading and coastlines. A's S00 is a marbled field of irregular lobes and veins with a large black hatched void. In greyscale (row 3) they separate on structure alone.
4. **Not P04.** No wedge, spoke or radial fill.
5. **Not P05.** P05 is a dotted texture. A has no dots; marks are areas.
6. **Not P06.** No traces, no lens over content.
7. **Not P07.** No bars, no horizontal cut; P07 is orange vertical stripes.
8. **Composition.** P04, P05 and P07 put a two-line headline lower-left over a frame-filling disc. A's headline is top-left above the arc, with a mono ledger lower-left.

**The watch item: S03b (PLACES) against P03: mitigated, QA to confirm.** In greyscale, the equal-area PLACES disc shown *whole and centred* (the sketch `tissue-s03b-d.png`, row 3, last tile) is the closest P08 frame to P03's globe: both are round, mottled and fully in frame. Mitigations, binding:
- the disc is **never fully inside the frame on D** (G2 is cropped at the right and bottom, section 3.3);
- there is **no limb darkening**: the lamp gradient is off-centre (up-left), so the rim is not uniformly dark;
- the state veins (absences) are always present, and P03 has none.

Rendered check: `design/sketches/p03-p08-pair.png` (`compose_p03_pair.py`) places the real P03 S00 end frame beside P08 S03b at the binding G2 crop and uncropped, in colour and greyscale. Read at 240px:
- Without hue, P03 is a regular two-direction grid of square cells wrapped by a limb, with text centred over it. P08 is irregular organic cells with dark state veins, a solid black hatched void, and text in its own column. They separate on structure.
- The overall gestalt, a round mottled disc, still overlaps somewhat, and the G2 crop only partly breaks it. So this is **mitigated, not closed**.

The QA open/close sheet repeats the pair with real build frames (MOTION_SYSTEM test 15), and the independent QA reviewer rules on it.

![P03 vs P08 S03b, colour and greyscale](../design/sketches/p03-p08-pair.png)

**Why A gets 4, not 5, for "never a choropleth or chart".** Any area shaded by value is, technically, a choropleth. The fences are in section 7 (criteria 1, 2, 21):
- no US silhouette;
- no basemap;
- no gradient legend bar;
- no zoom or pan buttons on a map;
- no convex territories and no round bubbles;
- seams are light, never lines.

**Why A gets 4 for feasibility and mobile.** The two layouts must be solved offline, exactly and with a shared topology (DR-1), which is real work for the data agent. On M the disc shows about 55% of its area, so small counties need tap or search to name.

### Selection: A, "The Tissue", with one graft

A is the only concept where the analytical objects are the geometry itself:
- the weighting is the area;
- the estimate is the light;
- the release's gaps are holes;
- smoothing is a change of hue that moves only the light it should.

- **From B: one continuous thing.** The Thread's best quality was that the country is one object. A keeps it: the disc never breaks apart; it divides and fuses.
- **Departures from MASTER_PLAN.**
  - "Concentric population rings ... settle onto the county map" is replaced by the Tissue, which never becomes a conventional map (P01, P05 and P07 collisions).
  - "Population points connecting into regions" becomes cells dividing out of one body (S00) and fusing back (S08).
  - "Indicators rising as surfaces" becomes the relight: estimates rise as light through the cells.
  - "Fluid lens switching" becomes the measure, type, weighting and smoothing switches (P06 owns "Lens" as a name).
  - "A light, accessible high-contrast theme" was already replaced by the shared black base.
- County Health Rankings is excluded (licence); ACS is replaced by PEP (key).

---

## 3. Experience blueprint (phase 16)

### 3.1 Chapter-to-scene map

| Scene | Directive chapter | Nav label | Track | Kind |
|---|---|---|---|---|
| S00 Opening | Health has an address (intro) | (none, overlay) | 0 (fixed overlay, 4.6s or less) | Timed division, skippable |
| S01 Big Idea | One question, 3,144 places | ADDRESS | 200vh | Scrubbed blur reveal; disc moves aside |
| S02 Origin of the Data | Estimates, two percents, absence, sources | ESTIMATES | 300vh | Story-card deck |
| S03a Mechanism I | Where the people are | PEOPLE | 300vh, 4 steps | Relight by measure (PEOPLE, CRUDE) |
| S03b Mechanism II | Every county counts once | PLACES | 300vh, 3 steps | Reweigh, then the type cut |
| S04 Transformation | Small places, pulled in | SMALL PLACES | 300vh, 3 steps | RAW vs SMOOTHED; wide intervals |
| S05 Experiment | Measures that move together | TOGETHER | 250vh, 3 steps | Agreement view of a measure pair |
| S06 Consequences | Beds have an address too, then the queue | BEDS | 300vh, 4 steps | Beds per 1,000; NHSN week strip; the Ward |
| S07 Evidence | How we know | EVIDENCE | 250vh, 7 exchanges | Argument stack |
| THE SLIDE | Free exploration | THE SLIDE | 100dvh minimum, normal flow, not pinned | Explorer and queue calculator |
| S08 Conclusion | Health has an address, again | (none; THE SLIDE stays active) | 200vh | Fuse and divide again on the visitor's lens |

Total about 2,400vh. If the QA recording shows fatigue, cut S06 to 250vh first (drop step 2's week strip into THE SLIDE), then S02 to 250vh.

### 3.2 Global layout constants

- **Viewports:** D = 1440x900, T = 768x1024, M = 390x844 (compact desktop 1024-1279 per ED #30 inherits D geometry scaled by width/1440).
- **Grid:**
  - D: 12 columns, 96px side margins, text column x 96-560.
  - T: 8 columns, 48px margins.
  - M: 4 columns, 16px margins.
- **Nav:** bottom bar 12px from the bottom on D. On T/M, a 160x32 MENU pill at the bottom centre showing the current section name, plus SKIP INTRO / REPLAY at the bottom right.
- **Safe zone:** nothing interactive within 64px of the bottom on D, 72px on T/M.
- **One WebGL2 canvas** (fixed, viewport-sized, DPR capped at 2 on D and 1.5 on M) draws the Tissue and the Ward. A static **bloom canvas** at 1/4 resolution is redrawn only after a settle (never per frame) and used in S00 and S08.
- **The DOM** holds all text, controls, the ledger, state labels (absolutely positioned spans re-placed on camera change), the inspector and the caption.
- **Hit testing:** a 1/2-resolution pick buffer (cell id encoded in RGB) rendered on demand at pointer rest (100ms), never per frame.

### 3.3 Geometry states (exact)

`c` = disc centre in CSS px, `R` = radius.

| State | D 1440x900 | T 768x1024 | M 390x844 | Notes |
|---|---|---|---|---|
| **G0 Giant** (S00, S01 start, S08 echo) | c (980, 520), **R 640** (diameter 1.42 x frame height). Left arc visible from x 340; top and bottom cropped; right cropped | c (470, 650), R 620 (1.21 x height). Left arc visible below the headline from y 300; right and bottom cropped | c (195, 700), **R 520** (1.23 x height). Top arc visible at y 180-250 under the headline; both sides and the bottom cropped | **Diameter at least 1.2 x frame height on every viewport; part of the edge visible outside every scrim; headline never lower-left.** Sketches `tissue-s00-d.png`, `tissue-s00-m.png` |
| G1 Aside (S01 end, S02 backdrop at 20%) | c (1140, 560), R 420 | c (500, 760), R 340 | c (195, 720), R 300 | |
| G2 Scene (S03a-S05) | c (1060, 500), R 460: right edge cropped at x 1440 (disc to 1520), bottom at 900 (disc to 960) | c (420, 700), R 380 | c (195, 560), R 300 (both sides cropped 105px) | **Never fully in frame on D or M** (the P03 watch item) |
| G4 Ward (S06 steps 3-4) | Ward c (1060, 470), R 340; the Tissue at 12% behind it at G2 | Ward c (384, 660), R 300 | Ward c (195, 520), R 210 | The Ward is a different object (equal bed cells), never confused with the Tissue: its caption always reads `ONE HOSPITAL OF {{c}} BEDS · SIMULATED` |
| G5 Slide (THE SLIDE) | c (440, 520), R 360 | c (384, 400), R 300 | c (195, 330), R 220 | Panel and inspector at right (D), bottom sheet (T/M) |

- **Interpolation.** Between states, `c` moves linearly and `R` in log space. These are camera moves; they never animate data.
- **Text never on cells.** Statements sit in the text column or on a scrim; the scrim at G0 D is a left-to-right black gradient (x 0-760, y 60-330, 92% to 0) behind the headline only.
- **Arithmetic check.** `k` (PEOPLE, D G0) = 262,083,034 / (π x 640²) = 203.7 adults per px². Los Angeles County (about 7.7 M adults, to be read from `pop18_places`) is about 37,800 px², roughly a 220px lobe. Loving County (30 adults) is 0.15 px²: merged ink, named only by search and in the ledger.

### 3.4 Scenes

Each scene lists composition, data, insight, honesty tags, interactions, transition out and states.

**Shared state UI** (every data-backed scene):

- **Initial:** the disc's outline-free silhouette at 8% white (the layout file, on the post-LCP path) with no light. Headings are sharp.
- **Loading:** the mono line `LOADING ESTIMATES · 42%`. The percentage is bytes read / Content-Length; with no length, no %.
- **Error:** `COULD NOT LOAD {{file}} (HTTP {{code}})` plus a `RETRY` square button that re-runs the same fetch. A schema-guard failure reads `{{file}} FAILED ITS CHECKS`, also with RETRY. A WebGL failure falls back to Canvas2D silently and logs it; a Canvas2D failure shows the data table.
- **Empty:** scene-specific copy, never a blank disc (for example a state filter with no published values: `NO PUBLISHED ESTIMATES FOR {{state}} IN THIS MEASURE · {{reason}}`).
- **Ready:** normal render.
- **Disabled:** a control that cannot apply is `aria-disabled`, 50% white, with the reason in a tooltip (AGE-ADJUSTED under PEOPLE: `COUNTS OF PEOPLE USE CRUDE PREVALENCE ONLY`).
- **Reset:** scene-specific (below).

There are no spinners and no artificial delays.

#### S00 Opening: Health has an address (overlay, 4.6s or less)

- **Composition.** Pure black. Timeline in MOTION_SYSTEM 5.1:
  1. Corner labels appear.
  2. One undivided disc of light (flat violet stop 3, no glow) is present at G0 from 300ms. It is a hard-edged disc, cropped as G0, never a smooth orb.
  3. **Division:** craquelure seams open: 4 Census regions, then 51 state territories, then 3,144 county seams as light dips.
  4. **Relight:** cells take their GHLTH crude light, west to east; status 2 (KY, PA) cells go dark and hatch last, with the ledger line counting up beside them.
  5. Headline sharpens, chip and nav enter.
- **Data:** `counties.json`, DR-1 layout (PEOPLE), DR-3 lens file for GHLTH, `meta`, `facts`.
- **Per viewport.**
  - **D:** headline 96px, 2 lines, at x 96, y 96-280 (top-left; its right end overlaps the disc's left arc by about 100-150px, on the top-left scrim, so the arc stays visible below and right of it). Disc G0. Ledger of absence at x 96, y 620-720 (13px mono on a 72% black panel). Chip at y 790.
  - **T:** headline 64px, 2 lines at x 48, y 72-200; disc G0-T; ledger at y 820-900 over a scrim band.
  - **M:** headline 44px, 2 lines at x 16, y 56-140; chip at y 172; disc G0-M with its top arc at y 180; ledger collapsed to one line above the MENU pill: `KY, PA NOT IN THIS RELEASE · 1 SUPPRESSED`.
- **Corner labels.** Top-left `HEALTHSCAPE` (13px). Top-right line 1: `{{measure.label}} · CRUDE · {{year}} BRFSS · PLACES 2025`; line 2 (50%): `AREA = ADULTS · BRIGHTER = MORE ADULTS REPORT IT`.
- **Ledger of absence** (D/T): four lines with their glyph swatches:
  - `{{n_published}} COUNTIES ESTIMATED`
  - `{{n_not_published}} NOT IN THIS RELEASE: {{states_not_published}} · {{adults_not_published_m}} M ADULTS`
  - `{{n_suppressed}} SUPPRESSED (UNDER 50 PEOPLE): {{names}}`
  - `{{n_wide}} WIDE INTERVAL: HATCHED, STILL SHOWN`
- **LCP rule.** `h1[data-hero]` is in the DOM from first paint as ghost text (opacity 0.55, blur 12px), never opacity 0. Nothing but fonts, CSS and the h1 is on the LCP path; the layout and lens files load after first paint.
- **Insight.** The same question asked of every county gives a different answer by address, and some addresses are not in the answer at all.
- **Interactions.** SKIP INTRO visible from 0ms; Esc, wheel, touch or key scroll completes in 350ms. Plays once per session (`sessionStorage` in try/catch). REPLAY INTRO in the nav and S08.
- **Transition to S01.** None: the S00 end state is S01's start.
- **States.** If the layout is not ready by 1.2s, the undivided disc holds and the headline sharpens alone; the division plays when data arrives (within 6s), else the end state fades in over 350ms. If the lens fails, the disc stays divided and unlit with `COULD NOT LOAD ESTIMATES · RETRY`. No light is drawn without data.

#### S01 Big Idea: one question, 3,144 places (200vh)

| p | Change |
|---|---|
| 0-0.4 | Scrubbed. Headline scales 96px to 44px and moves to y 64 (D). Disc G0 to G1; scrim fades; ledger fades to its compact one-line form |
| 0.35-0.75 | Statement 2 blur-reveals: 64px (D), 48px (T), 36px (M) |
| 0.6-1 | Two notification cards type in |

- **Statement 2:** "One question, asked of every county."
- **Cards** (radius 8, padding 24; 13px mono header at 50%, 18px body):
  - **Card 1** (`#161616`): `FROM: CDC PLACES / 2025 RELEASE` · `{{n_measures}} MEASURES FOR {{n_counties}} COUNTIES. MODEL-BASED ESTIMATES FROM A NATIONAL SURVEY, NOT COUNTS OF PATIENTS.` Tag OBSERVED.
  - **Card 2** (`#690DE2`, white text): `FROM: THE CENSUS BUREAU / VINTAGE 2025` · `{{adults_m}} M ADULTS, ONE CELL PER COUNTY. THE DISC'S AREA IS THEM.` Tag OBSERVED.
- **Placement.** D cards x 96-456, y 540-760, never over the disc. T full width minus 96 under the statement. M stacked above the disc, one-line bodies.
- **Interactions.** Hover or tap a cell: tooltip (interaction 9, tooltip only).
- **Transition to S02.** Disc dims to 20% and holds at G1 as the deck backdrop.
- **States.** Missing facts: cards do not render.

#### S02 Origin of the Data: estimates, two percents, absence, sources (300vh)

The shared horizontal story deck: D cards 360x620 (8px gap, active centred at x 720); T 320x600; M 300x560. Card anatomy: chip, 4-segment progress, serif title (40/32/28px), visual zone, mono body (18/15/14px), tag bottom-left.

| # | Fill | Title | Visual zone | Data | Tag |
|---|---|---|---|---|---|
| 1 | `#161616` | "An estimate, not a count." | `meta.caveats.places_model_based` and `places_no_evaluation` verbatim (uppercased), with the source chain as 3 mono lines: `BRFSS {{year}} SURVEY → SMALL-AREA MODEL → COUNTY ESTIMATE ± 95%`. One county's interval bar (the hero county, DR-6) | `meta.caveats`, DR-6 | OBSERVED |
| 2 | `#690DE2`, white text | "Two kinds of percent." | Two numbers for the same county and measure, side by side, never subtracted: `CRUDE {{v_c}}%` and `AGE-ADJUSTED {{v_a}}%`, each with its one-line meaning: `SHARE OF THIS COUNTY'S ADULTS` / `AS IF IT HAD THE STANDARD AGE MIX` | DR-6 (a county with a large gap) | OBSERVED |
| 3 | `#161616` | "What is missing stays missing." | The three absence swatches with their counts for the hero measure and the social-needs coverage line `SOCIAL-NEEDS MEASURES: {{n}} COUNTIES IN {{states}} NOT IN THIS RELEASE ({{share}}% OF ADULTS)`, from `measures[]` and `reconciliation.not_published_ledger`, `suppression_ledger` | `measures`, `reconciliation` | OBSERVED |
| 4 | `#161616` | "Four sources, one ledger." | The join ledger as a falling count (`reconciliation.join_ledger`: `places_locations` → `places_county_locations` → `matched_places_pep` → `matched_places_boundary`), the POS bed ledger headline (`in_scope_beds`, `assigned_to_county_beds`, `unassigned_beds`), and the four `meta.sources[].attribution` lines | `reconciliation`, `meta.sources` | OBSERVED/DERIVED |

- **Insight.** Model-based estimates, typed, with every absence counted and every source named.
- **Interactions.** Progress segments are a `role="tablist"`; arrow keys jump between cards.
- **Transition to S03a.** Last card slides off left while the disc moves G1 to G2 and brightens to 100%.
- **States.** A missing artifact shows `UNAVAILABLE` plus RETRY on its card only.

#### S03a Mechanism I: where the people are (300vh, 4 stepped measures)

- **Composition.** D: disc at G2 (PEOPLE, CRUDE). Left column x 96-560: statement (64px), the **MEASURE** stepper (4 featured measures, DR-6), the caption, the **light ledger** (`MEDIAN {{median}}% · RANGE {{min}}-{{max}}% · {{n_published}} OF 3,144 PUBLISHED`), the swatch legend. T: statement and controls on top, disc below. M: statement (32px) top; disc G2-M; ledger as 2 lines; stepper in a bottom row above the MENU pill.
- **Behaviour.** p 0.12 / 0.36 / 0.60 / 0.84 step the measure (default order: GHLTH, DEPRESSION, DIABETES, LONELINESS; DR-6 confirms). Each step is a **relight** (MOTION_SYSTEM 5.5): area unchanged, light steps per cell. LONELINESS is chosen to show coverage: its step opens the 845-county social-needs void (11 states) in place, and the ledger line changes to say so.
- **Data:** DR-3 lens files, `measures[]`.
- **Insight.** Where the people are and how they answer: the big lobes are big because many adults live there; the voids are what this release cannot see.
- **Tags.** OBSERVED · MODEL-BASED; TYPE CRUDE always printed.
- **Interactions** (interaction 2): MEASURE (visitor-set, any p), cell hover/tap.
- **Transition to S03b.** p 0.94-1: back to GHLTH.
- **States.** **Empty:** a measure whose lens fails shows `UNAVAILABLE` on its step only. **Reset:** GHLTH.

#### S03b Mechanism II: every county counts once (300vh, 3 stepped states)

| p | State |
|---|---|
| 0.10 | **Reweigh** PEOPLE → PLACES (1.2s, interaction 3). Cities shrink to one cell each; rural states swell. The caption switches `AREA = ADULTS` → `AREA = ONE COUNTY EACH` at the midpoint. Ledger: `IN PEOPLE, {{top_n}} COUNTIES HOLD HALF THE DISC. IN PLACES, THEY ARE {{top_n}} CELLS OF 3,144.` (DR-6) |
| 0.40 | **The type cut** CRUDE → AGE-ADJUSTED (interaction 4): a 200ms black cut, then the age-adjusted light. Caption and chip change in the same frame. Ledger: `AGE-ADJUSTED: AS IF EVERY COUNTY HAD THE SAME AGE MIX. USE IT TO COMPARE PLACES.` |
| 0.70 | **Where age mattered most.** Cells whose crude and age-adjusted ranks differ by the top decile of |rank change| (DR-6, computed on ranks, never on value differences) keep their light; all others dim to 30%. Ledger: `{{n}} COUNTIES MOVE MOST WHEN AGE IS TAKEN OUT, MOSTLY {{pattern}}` (pattern from DR-6, not asserted here) |

- **Data:** DR-1 (both layouts), DR-3, `estimate.<type>.rank_pct`, DR-6.
- **Insight.** Weighting by people answers "how many"; weighting by places and adjusting for age answers "where is it unusual".
- **Tags.** OBSERVED · MODEL-BASED; rank change DERIVED (aqua readout).
- **Interactions:** WEIGHT `PEOPLE | PLACES`, TYPE `CRUDE | AGE-ADJUSTED` (disabled under PEOPLE with the reason), cell click.
- **Transition to S04.** Back to PEOPLE, CRUDE at p 0.96 (reweigh 800ms).
- **States.** **Reset:** PEOPLE, CRUDE.

#### S04 Transformation: small places, pulled in (300vh, 3 stepped states)

| p | State |
|---|---|
| 0.10 | **Wide intervals.** The -45 deg hatch appears on `wide_ci` cells; everything else dims to 60%. Ledger: `{{n_wide}} COUNTIES WITH WIDE INTERVALS · MEDIAN WIDTH {{w}} PTS · MOSTLY UNDER {{pop}} ADULTS` (DR-6). Disc in **PLACES** weighting (small counties visible) |
| 0.40 | **The pull** RAW → SMOOTHED (interaction 5): the disc changes hue to the luminance-matched Aqua ramp in 600ms (hue only), then over 1.2s each cell's light moves from its raw position to its smoothed position. Cells that move most are the small ones. Caption: `EMPIRICAL-BAYES SMOOTHED · DERIVED · BESIDE THE RAW VALUE, NEVER INSTEAD` |
| 0.72 | **Who moved.** Cells dim by shrinkage: full light at `eb.shrinkage` ≥ the 90th percentile, 25% below the median. Ledger: `MEAN SHRINKAGE {{mean}} · LARGEST {{max}} ({{county}})` from `measures[].eb.<type>` |

- **Data:** DR-3 (raw, smoothed, shrinkage, wide_ci), `measures[].eb`, `meta.caveats.second_smoothing`, `meta.thresholds`.
- **Insight.** A small county's estimate is less certain; smoothing borrows strength from its state and pulls it in. The raw estimate is still the published one.
- **Tags.** Raw OBSERVED; smoothed, shrinkage DERIVED. `meta.caveats.second_smoothing` verbatim always visible in the smoothed state (PLACES estimates are already model-based; smoothing them is a second smoothing).
- **Interactions:** `RAW | SMOOTHED` (visitor-set), cell click (inspector shows both side by side).
- **Transition to S05.** RAW, PEOPLE at p 0.96.
- **States.** EB null where raw is null: those cells stay in their absence look in both states. **Reset:** RAW.

#### S05 Experiment: measures that move together (250vh, 3 stepped pairs)

- **Composition.** D: disc at G2 (PLACES, TYPE as set). Left column: statement, the **PAIR** picker (A and B), TYPE switch (one type for both), the rho line, the agreement legend, and the two caveats.
- **Agreement view.** Each county with both values published is lit by **agreement**: full light (violet stop 6) where A and B fall on the same side of their medians, 25% (stop 2) where they disagree. Counties missing either measure keep their absence look. Legend: `BRIGHT: BOTH ABOVE OR BOTH BELOW THE MEDIAN · DIM: ONE ABOVE, ONE BELOW`. This is not a bivariate colour map: one ramp, two levels, words.
- **Behaviour.** p 0.12 / 0.45 / 0.78 step through three `correlations.top_pairs` (DR-8 picks one strong positive, one strong negative, one near zero).
- **rho line.** `SPEARMAN ρ {{rho}} · n {{n}} COUNTIES · {{TYPE}}` (aqua, DERIVED).
- **Always visible:** `correlations.not_causal`, `correlations.model_inputs_caveat`, `meta.caveats.ecological`, verbatim.
- **Data:** `correlations` (crude and age_adjusted separately), DR-3, `measures[].distribution.<type>.median`, DR-8.
- **Insight.** Some measures rise and fall together across counties. That is a pattern among places produced partly by one shared model, not evidence that one causes the other.
- **Interactions** (interaction 6): PAIR (any of 40x40, visitor-set), TYPE.
- **Transition to S06.** The agreement fades; disc back to PEOPLE, CRUDE GHLTH light at 30%.
- **States.** A pair with n under 30 (DR-8 sets the floor) is disabled with `TOO FEW COUNTIES WITH BOTH`. **Reset:** the first top pair, CRUDE.

#### S06 Consequences: beds have an address too, then the queue (300vh, 4 stepped states)

| p | State |
|---|---|
| 0.08 | **Beds per 1,000.** The disc (PEOPLE) relights with `counties.beds_per_1000` (POS, OBSERVED) on the violet ramp by its own deciles (DR-6). Counties with `beds_total = 0` are **unlit** with no hatch (`NO ACTIVE HOSPITAL IN THIS COUNTY`, a real zero); CT (`beds_status 1`) takes the sparse hatch with `NOT ASSIGNABLE TO A COUNTY`. Ledger: `{{in_scope_beds}} BEDS IN {{in_scope_hospitals}} HOSPITALS · {{counties_zero}} COUNTIES WITH NONE · TOTAL BEDS, NOT STAFFED BEDS` |
| 0.32 | **The week strip** (state level, OBSERVED): under the disc (D) or above it (M), one row: the selected state's NHSN `occupied / beds` per week as a row of 8px squares lit by occupancy (never a line chart), with the two `meta.series_breaks` drawn as 8px gaps labelled `VOLUNTARY REPORTING` and `MANDATE RESUMES`. Default state from DR-6. `STATE LEVEL ONLY: NHSN DOES NOT PUBLISH COUNTIES` |
| 0.55 | **The Ward** (G4, SIMULATED). The Tissue dims to 12%; a smaller disc of `c` equal bed cells (default `capacity_model.defaults.c`) forms in front of it by division (the S00 grammar at small scale). Lit cells = mean occupied beds (`occupancy x c`); the scenario's added load (`surge`) lights further cells with a violet hatch; the expected queue (`lq`, rounded) appears as hollow dashed square cells in a **straight row beside the Ward** (D: a horizontal row starting 32px right of the Ward's rightmost point at its centre height, wrapping to a second row; M: a row under the Ward), at most 20 cells, then `+{{n}}` text. Nothing is ever placed on or along the rim. Readouts: `OFFERED LOAD {{a}} ERLANGS · ρ {{rho}} · P(WAIT) {{p_wait}} · MEAN WAIT {{wq_over_los}} x LENGTH OF STAY` |
| 0.80 | **Push it.** The SURGE slider is live; the ward relights per value; past ρ ≥ 1 the status reads `UNSTABLE QUEUE: ρ ≥ 1, THE WAIT GROWS WITHOUT LIMIT` (warning colour) and the queue row stops at 20 cells and shows `+{{lq}}` text only (no infinite cells) |

- **Data:** `counties.{beds_*, beds_status}`, `states.nhsn`, `capacity_series`, `meta.series_breaks`, `capacity_model.{defaults, presets, hospital_size_quantiles, state_baseline_occupancy, limitations, scale_note, no_individual_advice}`, browser Erlang-C (parity against `capacity_test_vectors`), DR-7.
- **Insight.** Beds are unevenly placed, and a ward that runs near full has a waiting time that grows sharply, not linearly, as the last beds fill.
- **Tags.** Beds and occupancy OBSERVED; per-1,000 DERIVED; the Ward SIMULATED with `no_individual_advice`, `scale_note` and `limitations[0]` verbatim always visible.
- **Interactions** (interaction 7): STATE (week strip and occupancy preset), HOSPITAL SIZE (presets from quantiles), OCCUPANCY, SURGE, LENGTH OF STAY.
- **Transition to S07.** The ward fuses into the Tissue (reverse division, 800ms); all dims to 15% at G1.
- **States.** Erlang-C port failure (a parity self-check at scene entry, DR-7): readouts fall back to the precomputed `curves` with `PRECOMPUTED · PYTHON` and the sliders snap to curve grid points. **Reset:** defaults.

#### S07 Evidence: how we know (250vh, 7 stepped exchanges)

The argument stack: a grey objection card, then a violet answer card (`#690DE2`, white text) with a mini-visual. Older cards recede.

| # | Objection (`#292929`) | Answer | Mini-visual | Tag |
|---|---|---|---|---|
| 1 | "DID CDC COUNT THESE PEOPLE?" | No. A survey plus a small-area model; every county value is an estimate with an interval | Hero county interval bar | OBSERVED |
| 2 | "WHY ARE KENTUCKY AND PENNSYLVANIA DARK?" | They are not in this release for the 2023 measures. We never fill a gap | The KY/PA void cropped from the disc | OBSERVED |
| 3 | "WHICH PERCENT SHOULD I USE?" | Crude to count people; age-adjusted to compare places. Never both at once | The two numbers from S02 card 2 | OBSERVED |
| 4 | "IS THE SMOOTHED NUMBER MORE TRUE?" | It is steadier, not truer. It is DERIVED, shown beside the raw value | One county raw vs smoothed | DERIVED |
| 5 | "DOES ONE THING CAUSE THE OTHER?" | `correlations.not_causal` | The S05 rho line | DERIVED |
| 6 | "WILL I WAIT FOR A BED?" | `capacity_model.no_individual_advice` | The ward at defaults | SIMULATED |
| 7 | "WHO STANDS BEHIND THIS?" | `meta.sources[].attribution` for all four; no endorsement implied | Source rows | OBSERVED |

- **Per viewport.** D: objection left, answer offset (+24, +16). M: only the latest exchange, older ones as slivers.
- **States.** A missing artifact drops that mini-visual and shows `UNAVAILABLE`.

#### THE SLIDE: free exploration (100dvh minimum, normal flow, not pinned)

- **Composition (D).**
  - Top-left: `THE SLIDE` (13px), the serif 44px line "Put any measure under the light.", and the caption line.
  - The Tissue at G5.
  - **Control rail** (floating glass, square mono controls; active blocks `#690DE2`):
    - MEASURE (a searchable list of the 40 `measures[]` grouped by `category`)
    - TYPE `CRUDE | AGE-ADJUSTED`
    - WEIGHT `PEOPLE | PLACES`
    - VALUES `RAW | SMOOTHED`
    - STATE (filter: other states dim to 20%)
    - FIND A COUNTY (native `datalist` over `name` + `state`)
    - RESET
  - **Inspector** (story-card anatomy, 360x560, right): see interaction 9.
  - **Queue calculator** collapsed under the rail: the S06 controls and the ward at small size.
- **T.** Disc on top, rail as chip rows, inspector as a bottom sheet.
- **M.** Disc at G5-M; a `CONTROLS` square opens a bottom sheet with all controls in 44px rows; inspector as a bottom sheet.
- **Cross-filter contract.** One store `{measure, type, weight, values, state, selected, compare}`. Disc, caption, legend, ledger, inspector and URL hash derive from it through pure selectors. Invariants, tested in Vitest:
  - type and weight are never in a forbidden pair (AGE-ADJUSTED with PEOPLE);
  - every lit cell's colour equals `ramp(decileRank(value))` for the store's measure, type and values;
  - no cell with `status ≠ 0` is ever lit;
  - the ledger counts equal `measures[]` counts for the store's measure and type.
- **States.** As shared; STATE with no published values shows the empty copy.

#### S08 Conclusion: health has an address, again (200vh)

| p | What happens |
|---|---|
| 0-0.35 | Scrubbed. The disc (the visitor's last SLIDE lens, or GHLTH crude) returns to **G0**; the top-left scrim rises |
| 0.35-0.65 | Serif paragraph blur-reveals (D 44px at x 96-760, y 96-330; T 36px; M 28px) |
| 0.70 | **The echo** (stepped, once per down-crossing). County seams close (cells fuse into states, then regions, then one undivided disc, 1.2s), hold 400ms, then **divide again** in the S00 cadence and relight on the visitor's lens. Absences stay dark throughout: the fuse never fills them, it only removes seams around lit cells (absent cells fuse to one dark void) |
| 0.80-1 | Links: `→ OPEN THE SLIDE`, `→ REPLAY THE INTRO`, `→ METHODOLOGY`, `→ SOURCE CODE`; full attributions in the footer |

- **The echo is the opening's own choreography:** the same giant G0 disc dividing. It is none of these: P01's rising horizon arc, P02's orb regrowth, P03's push into a surface, P04's radial drain and refill, P05's dissolve and re-sort of grains, P07's dock closing and reopening.
- **Footer:** all four `meta.sources[].attribution`, the PLACES caveats, `NOT MEDICAL ADVICE`, the author.

---

## 4. Signature interactions

Twelve interactions; seven are driven by visitor-set analytical parameters (P).

| # | Name | Category | P |
|---|---|---|---|
| 1 | The Division | Cinematic intro transformation (S00) | |
| 2 | Relight | Measure change, coverage made visible (S03a, THE SLIDE) | P |
| 3 | Reweigh | Major data-driven transformation PEOPLE ↔ PLACES (S03b, THE SLIDE) | P |
| 4 | Two Percents | Type cut CRUDE / AGE-ADJUSTED (S03b, S05, THE SLIDE) | P |
| 5 | The Pull | RAW / SMOOTHED with shrinkage (S04, THE SLIDE) | P |
| 6 | Agreement | Correlation of a measure pair (S05) | P |
| 7 | The Ward | Erlang-C queue, browser computed (S06, THE SLIDE) | P |
| 8 | Source Deck | Story cards (S02) | |
| 9 | County Inspector and Find | Contextual inspection and search | |
| 10 | Argument Stack | Editorial evidence (S07) | |
| 11 | Divide Again | Memorable closing (S08) | |
| 12 | The Slide | Free exploration (all of 2-7 together) | P |

### 1. The Division (S00)
- **Inputs:** time; Skip, Esc, any scroll.
- **State:** `intro: 'playing' | 'done'`, `t` ms.
- **Data:** DR-1 PEOPLE layout with region/state ids, DR-3 GHLTH lens, `measures[]`, `facts`.
- **Visual output:** undivided disc, seams opening by level, relight west to east, absences last, headline, nav.
- **Keyboard:** Esc or Enter on SKIP. Focus starts on SKIP INTRO.
- **Reduced motion:** the end state at once.
- **Text alternative:** "Animated introduction: a large disc of light divides into regions, then states, then 3,144 counties. Each county takes a brightness from the share of its adults reporting fair or poor health. The area of each county is its number of adults. Kentucky and Pennsylvania stay dark because they are not in this release."
- **Test:** SKIP visible at 100ms; nav within 400ms of the click; LCP element `h1[data-hero]`; at the end state Σ cell areas (PEOPLE) = π R² within 1e-6 relative and each cell's area / π R² equals its adult share within DR-1's published tolerance; zero lit cells with `status ≠ 0`.

### 2. Relight (S03a) [P]
- **Inputs:** scroll steps, MEASURE.
- **State:** `{measure}`.
- **Permitted values:** the 40 `measures[].id`.
- **Data:** DR-3 lens files (lazy, one per measure), `measures[]`.
- **Visual output:** per-cell light steps; absences open or close in place; ledger and legend.
- **Keyboard:** MEASURE is a listbox; Left/Right on the focused disc step featured measures.
- **Reduced motion:** instant swaps.
- **Test:** for 3 measures (one 2023, one 2022, one social-needs) the count of lit cells equals `n_published.crude`; cells with `status 2` equal `n_not_published`; the legend values equal the deciles.

### 3. Reweigh (S03b) [P]
- **Inputs:** scroll step, WEIGHT.
- **State:** `{weight: 'people' | 'places', t}`.
- **Data:** DR-1 (both layouts, shared vertices).
- **Visual output:** vertex-wise morph; caption switch at t 0.5.
- **Reduced motion:** a cut.
- **Test:** at t 0 and 1, every cell's rendered area matches its layout area within 0.5px² (or 1% for cells above 50px²); the vertex count is identical in both layouts; at t 0.5 no cell has negative signed area (no fold-over, DR-1 guarantees monotone interpolation or supplies a midpoint layout).

### 4. Two Percents [P]
- **Inputs:** TYPE.
- **State:** `{type}`, constrained by weight.
- **Visual output:** 200ms black cut, new light, caption and chip.
- **Test:** no frame ever renders a mix (the debug hook reports one type per frame; during the cut, zero lit cells); AGE-ADJUSTED is `aria-disabled` under PEOPLE.

### 5. The Pull (S04) [P]
- **Inputs:** scroll steps, `RAW | SMOOTHED`, cell click.
- **State:** `{values: 'raw' | 'smoothed', t}`.
- **Data:** DR-3 (value, eb.smoothed, eb.shrinkage), `measures[].eb`.
- **Visual output:** hue change (600ms) then light travel (1.2s); shrinkage dim view.
- **Reduced motion:** two static discs side by side (RAW, SMOOTHED) plus the toggle.
- **Test:** at t 1 each cell's colour equals the Aqua ramp at the smoothed value's decile position (deciles from the RAW distribution, so both use one scale; DR-3 confirms); a luminance histogram of the RAW and SMOOTHED discs differs only by the smoothed values (hue swap alone changes no luminance, measured in a WebGL readback); null EB cells unchanged.

### 6. Agreement (S05) [P]
- **Inputs:** scroll steps, PAIR, TYPE.
- **State:** `{a, b, type}`.
- **Data:** `correlations`, DR-3 for a and b, medians.
- **Visual output:** two-level light by concordance; rho line; caveats.
- **Keyboard:** two listboxes.
- **Reduced motion:** instant.
- **Test:** rho and n equal `correlations.<type>.rho[a][b]` and `n[a][b]`; the concordant cell count recomputed from the lens files is within 0 of DR-8's published count; the caveats are present whenever the scene is active.

### 7. The Ward (S06) [P]
- **Inputs:** HOSPITAL SIZE (presets), OCCUPANCY, SURGE, LENGTH OF STAY, STATE (occupancy preset).
- **State:** `{c, occupancy, surge, los_days}`.
- **Permitted values:** from `capacity_model.defaults` and `presets`, ranges in DR-7.
- **Computation:** TypeScript Erlang-C (log-space recursion for large c), the same formulas as `capacity_model.formulas`.
- **Visual output:** lit and surge-hatched bed cells, the straight waiting row beside the Ward; readouts; unstable state.
- **Keyboard:** sliders are `input type="range"` with visible values; presets a radio group.
- **Reduced motion:** instant relight.
- **Test:** all `capacity_test_vectors` pass within `tolerance_abs` / `tolerance_rel` (Vitest and Playwright); `wq_over_los` invariant to LOS; at ρ ≥ 1 `stable = false` and no finite wait is printed; `no_individual_advice` visible.

### 8. Source Deck (S02)
- **Inputs:** scroll; tablist keys.
- **Visual output:** row translation, active progress segment, card visuals.
- **Reduced motion:** 4 cards stacked vertically.
- **Test:** card 4's ledger counts equal `reconciliation.join_ledger` and each falling line is the previous minus its stated drop; card 3's counts equal `measures[]` for the hero measure.

### 9. County Inspector and Find
- **Inputs:** cell click or Enter; FIND (datalist).
- **State:** `{selected: index | null}`.
- **Visual output:** the selected cell keeps full light with a 1px white inner edge for as long as it is selected (the only white edge on the disc); others dim to 55%. Inspector card:
  - `{{name}}, {{state}}` · `{{pop18_places}} ADULTS · {{pop_class_legend}}`
  - `{{measure}} · {{TYPE}}`: `{{value}}% ({{low}}-{{high}}, 95%)` with the interval bar
  - `SMOOTHED {{eb.smoothed}}% · SHRINKAGE {{eb.shrinkage}}` (aqua, DERIVED)
  - `NATIONAL RANK {{rank_pct}}` (DERIVED)
  - status line for status 1/2 (no value, the reason in words)
  - beds line: `{{beds_total}} BEDS · {{beds_per_1000}} PER 1,000` or the CT / zero lines
  - `MODEL-BASED ESTIMATE · NOT A MEASUREMENT OF ANY PERSON`
- **Keyboard:** Tab reaches the disc; arrow keys move to the nearest neighbour cell in that direction (DR-1 adjacency); Enter opens; Esc returns focus.
- **Test:** every number equals the artifact field at the county index; FIND selects the right index for 5 sample names including a CT planning region and Loving, TX.

### 10. Argument Stack (S07)
- **Inputs:** scroll steps. **Reduced motion:** a vertical list. **Test:** answers 5-7 contain their bound fields verbatim.

### 11. Divide Again (S08)
- **Inputs:** scroll. **Reduced motion:** the static G0 disc on the visitor's lens with links. **Test:** at p 0.75 the debug hook reports R ≥ G0 R throughout; absent cells are never lit during fuse; the QA sheet compares S00 and S08 frames.

### 12. The Slide [P]
- **Inputs:** all controls of 2-7.
- **Test:** the cross-filter invariants (THE SLIDE); URL hash round-trips the store; RESET restores defaults.

---

## 5. Copy deck

Rules:
- Serif statements in sentence case. Mono copy in uppercase.
- A line bound to an artifact field (`meta.caveats.*`, `correlations.not_causal`, `capacity_model.no_individual_advice`, etc.) is rendered from that field verbatim (uppercased where mono). Every other line here is design copy, owned by this document.
- Every number comes from section 6.
- No U+2014 or U+2015 dashes.
- Never "real-time", "live data", "AI", "predicts", "risk score", "you should", "your health", or any instruction about care.
- No sentence implies endorsement by CDC, Census, CMS or NHSN.

### S00
- H1: "Health has an address."

### S01
- Statement: "One question, asked of every county."

### S02
- Kicker: `WHAT THE NUMBERS ARE · AND WHAT THEY ARE NOT`
- Card 1: "An estimate, not a count." / `A NATIONAL SURVEY AND A STATISTICAL MODEL GIVE EVERY COUNTY A NUMBER AND A RANGE. NO ONE WAS COUNTED.`
- Card 2: "Two kinds of percent." / `CRUDE COUNTS THIS COUNTY'S ADULTS. AGE-ADJUSTED COMPARES COUNTIES AS IF THEY WERE THE SAME AGE. THEY ARE NEVER MIXED HERE.`
- Card 3: "What is missing stays missing." / `NOT IN THIS RELEASE, SUPPRESSED, OR UNCERTAIN: EACH LOOKS DIFFERENT, AND NONE IS EVER FILLED IN.`
- Card 4: "Four sources, one ledger." / `EVERY JOIN AND EVERY DROP IS COUNTED.`

### S03a
- Statement: "Where the people are."
- Kicker: `AREA = ADULTS · CRUDE PREVALENCE · ONE MEASURE AT A TIME`

### S03b
- Statement: "Every county counts once."

### S04
- Statement: "Small places, pulled in."
- Always (smoothed): `meta.caveats.second_smoothing`, uppercased.

### S05
- Statement: "Measures that move together."
- Always: `correlations.not_causal`, `correlations.model_inputs_caveat`, `meta.caveats.ecological`.

### S06
- Statement 1: "Beds have an address too."
- Statement 2 (the Ward): "The last beds fill slowly, then all at once."
- Always (Ward): `capacity_model.no_individual_advice`, `capacity_model.scale_note`.

### S07
- As the table in 3.4.

### THE SLIDE
- Line: "Put any measure under the light."
- Note: `ESTIMATES FOR PLACES, NOT PEOPLE. NOTHING HERE IS MEDICAL ADVICE.`

### S08
- Paragraph: "Three thousand places, one question, and a different answer at every address. Some answers are uncertain, some are missing, and none is a diagnosis. Health has an address; this is what the published numbers can say about each one."

---

## 6. Placeholder bindings and data requests

### 6.1 Bindings

EXISTS means the field is in a committed schema (`71ea11d`). DR means a data request.

| Placeholder | Source | Status |
|---|---|---|
| County directory, names, states, populations, pop class, beds | `counties.{fips, name, state, pop18_places, pop_places, pop_pep2025, pop_class, pop_class_legend, beds_total, beds_per_1000, beds_status, beds_status_legend, hospitals}` | EXISTS |
| Values, intervals, status, wide CI, EB, rank | `estimates/<ID>.{crude, age_adjusted}.{value, low, high, status, wide_ci, eb.{smoothed, shrinkage, sd}, rank_pct}` | EXISTS (too large for the client per measure: DR-3) |
| Measure labels, categories, years, deciles, medians, counts, EB summaries, states not published | `measures.measures[]` | EXISTS |
| Caveats, thresholds, series breaks, sources, status legend | `meta.{caveats, thresholds, series_breaks, sources, status_codes, tag_legend}` | EXISTS (reason for KY/PA: DR-11) |
| Join, suppression, not-published and bed ledgers | `reconciliation.{join_ledger, suppression_ledger, not_published_ledger, pos_bed_ledger, population_drift}` | EXISTS |
| Correlations, top pairs, caveats | `correlations.{crude, age_adjusted, measure_ids, top_pairs, not_causal, model_inputs_caveat}` | EXISTS (agreement counts: DR-8) |
| State NHSN, roll-ups | `states.{nhsn, rollup, rollup_note}`, `capacity_series` | EXISTS |
| Queue | `capacity_model.*`, `capacity_test_vectors.*` | EXISTS (slider ranges: DR-7) |
| County boundaries | `boundaries.geometry` | EXISTS (input to DR-1 only) |
| Disc layouts (PLACES, PEOPLE), adjacency, label points, region/state hierarchy | **DR-1** | DR |
| Compact per-measure lens files | **DR-3** | DR |
| Copy numbers (hero county, featured measures, KY/PA adults, top-N, rank movers, zero-bed counties, default state) | **DR-6** | DR |

### 6.2 Data requests

| ID | Request | Why the design needs it | Size |
|---|---|---|---|
| DR-1 | **Disc layouts.** `disc_layout.bin` + `disc_layout.json`: (a) **PLACES**: a flat equal-area tessellation of the unit disc into 3,144 simple polygons, seeded from county Albers positions (AK and HI as stated insets), every cell area π/3,144 within 0.5%, state territories contiguous (repair as in ED #41 and publish connectivity), no convex-territory solve; (b) **PEOPLE**: the same vertices warped by a diffusion (Gastner-Newman or fast flow-based) cartogram with a **no-flux circular boundary** so the outline stays a circle, area ∝ `pop18_places` within 1% for cells above 1e-5 of the disc and published error stats for the rest; (c) shared vertex arrays (int16 quantized, delta-encoded), triangle indices, per-vertex seam class (county / state / rim), a midpoint layout if linear interpolation folds any cell; (d) per-cell neighbour lists, state and Census region ids, state label points (pole of inaccessibility) for both layouts; (e) the sketch's measured failure modes as tests: max cell aspect ratio, no cell rounder than a threshold relative to its neighbours (bubble guard) | The Tissue, interactions 1, 3, 9; no client solve | ≤ 200 KB gz total, loaded after first paint |
| DR-2 | (folded into DR-1) | | |
| DR-3 | **Lens files.** `lens/<ID>.json` per measure: per type `value` (uint16 tenths), `status` (uint8), `wide_ci` (bit), `eb_smoothed` (uint16 hundredths), `eb_shrinkage` (uint8 /255), `decile_pos` (uint8: the value's continuous position 0-255 within the RAW deciles of that type; smoothed uses the same RAW deciles), packed as base64 typed arrays with a schema; plus `rank_pct` | One measure must load in one request at 60fps-friendly size; the full estimate files are up to 400 KB gz each | ≤ 25 KB gz per measure; GHLTH on the first-data path |
| DR-4 | **Chip strings.** In `meta.tag_legend` or per-artifact `tags`, the PLACES value chip text `OBSERVED · MODEL-BASED ESTIMATE` (the design must not invent tag text) | Chip text comes from artifacts | tiny |
| DR-5 | **Instability rule documented in facts.** `meta.thresholds.wide_ci_factor` exists; add per-measure counts of `wide_ci` by type to `measures[]` and the median interval width | S00 ledger, S04 | tiny |
| DR-6 | **facts additions** (each `{value, unit, tag, note}`; already present at `f655af9` and reused: `n_counties`, `pop_places_total`, `not_published_counties_2023`, `wide_ci_cells`, `counties_zero_hospitals`, `hospital_median_beds`, `hospital_p90_beds`, `nhsn_us_pct_occupied`, `top_corr_rho`, `eb_max_shift_pp`): adults total and KY+PA adults (2023 measures) and social-needs not-published adults (my measurement: 262,083,034; 13,841,937; 76,483,777); the four featured S03a measures (proposal: GHLTH, DEPRESSION, DIABETES, LONELINESS); a hero county for S02 cards 1-2 (a stable county whose crude and age-adjusted GHLTH differ by at least 3 points); `top_n` counties holding half the adults; S03b rank movers (top decile of |crude rank - age-adjusted rank| for GHLTH) and a one-line pattern computed from them; counties with `beds_total = 0`; beds-per-1,000 deciles; S06 default state (largest NHSN reporting coverage) | Copy numbers come from facts, computed in Python | tiny |
| DR-7 | **Queue UI ranges.** `capacity_model.controls`: min, max, step for c (or the presets only), occupancy, surge, LOS; plus a 5-vector self-check subset for scene entry | S06 sliders and the fallback | tiny |
| DR-8 | **Correlation pairs and agreement.** Three S05 pairs (strong positive, strong negative, near zero) per type, each with the concordant county count against medians; a minimum n floor | S05 steps and its test | tiny |
| DR-9 | **State roll-up note for age-adjusted.** Confirm `rollup_note` text is shown wherever `age_adjusted_wmean` appears (THE SLIDE state filter) | Honesty | none |
| DR-10 | **NHSN week strip.** Per state, the last 104 weeks of `occupied/beds` with null for unreported weeks and the break dates | S06 step 2 | ≤ 30 KB gz |
| DR-11 | **Why KY and PA are absent.** If CDC states a reason (PLACES or BRFSS 2023 documentation), add it verbatim to `meta.caveats` with its URL; otherwise the site says only "not in this release" | S07 answer 2 | tiny |

---

## 7. Hard rejection criteria

I fail the build on review if any of these is true:

1. **Any section reads as a choropleth dashboard.** A US-shaped map as a scene, a basemap, real county or state boundary strokes, zoom or pan buttons, a gradient legend bar, a KPI tile row, a framed chart with gridlines, or a solid sidebar panel. The S06 week strip fails if it becomes a line chart or grows axes.
2. **The Tissue becomes someone else's form or a library chart.** Any of: an outline or outer stroke; rings, concentric bands or guide circles; ticks or marks on the circumference; nodes, dots, grains or point marks; chords; radial lines, wedges, petals or spokes; rotation or angular encoding; a sweep; square cells or any two-direction grid; sphere shading, a limb or a terminator; a smooth glow disc; vertical or horizontal bars; a horizontal cut; convex state territories (the Voronoi-treemap look); round bubble cells (the circle-pack look); any mark placed on, around or along the outside of the rim (the Ward's queue is a straight row, never an arc).
3. **Absence is filled.** Any lit cell with `status ≠ 0`; any EB value drawn where raw is null; any neighbour, state or national value standing in for a missing one; status 1 and status 2 drawn alike; `wide_ci` cells hidden or unhatched.
4. **Types or weights mixed.** Crude and age-adjusted in one view, legend, correlation, tooltip or difference; AGE-ADJUSTED available under PEOPLE; a type change animated as a tween.
5. **Smoothed replaces raw.** A smoothed value without its DERIVED chip and the raw value beside it in the inspector; the Aqua and Violet ramps not luminance-matched (each stop within 0.05 contrast units); smoothed values in the Violet ramp.
6. **The area lies.** Under PEOPLE any cell's area off its adult share beyond DR-1's tolerance; `k` changed within a viewport; a cell size used to encode anything but adults (PEOPLE) or one county (PLACES).
7. **Provenance missing.** A disc view without its caption (measure, TYPE, year, AREA rule) and chip; `places_model_based` missing from S00 or any footer; `not_causal` or `model_inputs_caveat` missing in S05; attributions missing from S02 card 4, S07 or S08; any implied endorsement.
8. **Capacity overreaches.** A queue number without SIMULATED and `no_individual_advice`; a real hospital named; county-level occupancy implied; a finite wait printed at ρ ≥ 1; NHSN series breaks bridged.
9. **Any number on screen is not bound** to a contracted field, a stated arithmetic of them, a browser computation with parity, or a DR.
10. **Headline LCP later than 2.5s**, hero text starting at opacity 0, or layout/lens files on the LCP path.
11. **Any pinned scene traps the visitor:** reverse or rapid scroll stalls, a nav jump lands mid-morph, a control captures vertical scroll on touch.
12. **Mobile is a reflow of desktop.** M S00 (top arc under the headline), the M stepper row, the M ward, and the bottom-sheet SLIDE must be visibly different compositions; T must differ from both.
13. **Two consecutive scenes look the same** on the contact sheet: S03a (PEOPLE lobes relighting) vs S03b (equal cells, cut to age-adjusted); S04 (aqua) vs S05 (two-level agreement).
14. **A control does nothing** or changes unrelated values: RETRY doesn't refetch, RESET doesn't restore, a disabled control is silently applied.
15. **Contrast fails:** violet `#690DE2` as text or a line; 50% white under 13px; a ramp stop under 3:1 as a graphic.
16. **Any reference asset is used:** Blink fonts, wordmark styling, copy, images or video.
17. **The closing doesn't echo the opening:** it must be the same giant G0 disc, fusing and dividing again.
18. **A U+2014 or U+2015 dash appears** in the site copy.
19. **The giant circular composition is missing or undersized:** diameter under 1.2 x frame height at the S00 end state or S08 p 0.75 on any viewport; the disc fully inside the frame on D at G0 or G2; no part of the edge visible outside the scrims at G0.
20. **Advice or diagnosis is implied** anywhere ("you", "should", "risk", "safe", a recommendation about care).
21. **Chart-library look.** Any frame that could be mistaken for a d3 or Plotly choropleth, Voronoi treemap or bubble chart: flat swatch cells with drawn outlines, black county lines, equal-weight strokes on all seams, uniform saturation across a territory with no volume, a tooltip box with a default drop shadow, or the rim bloom outside S00 and S08.
22. **Composition repeats P04/P05/P07.** The S00 or S08 headline set lower-left over a frame-filling disc on D or T.
