# Motion system: Healthscape

The motion bible (phase 17) for "The Geography of Wellbeing". The visual system, scenes and
interactions are in `VISUAL_DESIGN.md`; this document says how everything moves, how fast,
what may never move, how it is rendered and how it is tested.
Author: Creative Director (task P08-CD-001), 2026-10-11.

## Contents

1. [Global principles and the six motion layers](#1-global-principles-and-the-six-motion-layers)
2. [Hard rules](#2-hard-rules)
3. [Token mapping](#3-token-mapping)
4. [The scroll engine and the Tissue transition model](#4-the-scroll-engine-and-the-tissue-transition-model)
5. [Animation specifications](#5-animation-specifications)
6. [Navigation, chapter jumps, interruption](#6-navigation-chapter-jumps-interruption)
7. [Operational state motion](#7-operational-state-motion)
8. [Reduced motion](#8-reduced-motion)
9. [Performance budgets and rendering](#9-performance-budgets-and-rendering)
10. [Technical stack recommendation](#10-technical-stack-recommendation)
11. [Motion test plan](#11-motion-test-plan)

---

## 1. Global principles and the six motion layers

1. **Motion performs the analysis. Nothing moves to decorate.** Every motion is the visible form of an operation:

   | Motion | Operation |
   |---|---|
   | The disc *divides*: seams open by level (regions, states, counties) | from one nation to its places (S00, S08) |
   | Cells *fuse*: seams close | the reverse, and the Ward returning into the Tissue |
   | Cells *relight*: each cell's light steps to a new value in place | a new measure |
   | Vertices *flow*: cells grow or shrink without moving apart | a new weighting (PEOPLE ↔ PLACES) |
   | A *cut* to black and back | a new rate type (crude ↔ age-adjusted): different questions, never interpolated |
   | Hue turns, then light *travels* | raw to smoothed: the hue says DERIVED, the travel is the shrinkage |
   | Absences *open* in place (black, then hatch) | a measure that the release does not cover there |
   | Bed cells *light* one by one, waiting cells *gather outside the rim* | offered load and the queue (SIMULATED) |

2. **In place. Never around, never away.** Cells never translate across the disc, never rotate, never orbit, never fly to a plane and never unfold. The disc's silhouette is a circle in every frame (the PEOPLE warp keeps the boundary). Nothing is ever placed on or along the rim: the Ward's waiting cells sit in a straight row beside it.
3. **Two motion modes,** from the reference:
   - **Scrubbed.** A pure function of scroll progress, reversible and stateless: G-state camera moves, card decks, word reveals, the S01 headline shrink, the S08 return.
   - **Stepped.** A threshold triggers a timed, retargetable transition: S03a measures, S03b reweigh and cut, S04 states, S05 pairs, S06 states, argument cards, the echo.
4. **Data is shown only at real states.**
   - A cell's light is always a published value (or its published EB value) for exactly one measure, one type and one weighting. During a relight, each cell steps from one real colour to another along the ramp (an interpolation in ramp position, never through a colour outside the ramp), and **no readout shows a value in transit**: the inspector and ledger swap on landing; numerals tween 600ms in a fixed `ch` box between two real values.
   - A type change is a cut, never a tween (VISUAL_DESIGN rule 2): an intermediate between crude and age-adjusted is a number that exists nowhere.
   - Absences are never interpolated: a cell entering status 1/2 goes dark at the start of the transition; a cell leaving it lights at the end. No half-lit absent cell ever exists.
5. **Status before shape.** The caption, chip and type label change first (200ms), then the disc moves.
6. **One luminous form at a time.** S00 and S08: the giant disc with rim bloom. S01-THE SLIDE: the disc at scene size; dimmed to 20% behind S02 cards and 15% behind S07; the Ward stands in front of a 12% Tissue in S06.
7. **Slow structure, quick data.** Camera moves 800-1200ms or scrubbed; reweigh 1200ms on scroll, 800ms in THE SLIDE; relight 600ms; hue turn 600ms; cut 200ms; numerals 600ms.
8. **Keyed continuity.** Every cell by county index (`counties.json` order); every vertex by its index in DR-1's shared vertex array; every bed cell by bed index 0..c-1 (lit in index order, so a load change lights or darkens the *last* cells, never shuffles them). Keyed things morph in place; nothing swaps identity.
9. **Settle, don't bounce.** No overshoot on data. Springs (damping ratio 1.0 or more) only on bottom sheets.
10. **The visitor always wins.** Any input retargets or completes an animation immediately; nothing queues.

### The six motion layers (directive requirement)

| Layer | Where it lives | Spec |
|---|---|---|
| 1. Intro | S00 The Division: corner labels, the undivided disc, seams by level, relight, absences, headline, nav | 5.1 |
| 2. Navigation transitions | Bottom bar active block, MENU pill label swap, chapter jumps with a stage fade, focus moves | 6 |
| 3. Scroll storytelling | G-state moves, S01 headline shrink, S02 deck, S03a-S06 stepped states, S07 stack, S08 echo | 4, 5.2-5.12 |
| 4. Component interaction | Segmented switches, measure listbox, sliders, presets, inspector, bottom sheets, FIND | 5.13 |
| 5. Data transitions | Relight, reweigh, the cut, the pull, absences opening, agreement relight, ward lighting, numerals | 5.5-5.10 |
| 6. Microinteractions | Hover dims, the selected cell's inner edge, chip hover, tooltip, RESET ✓, copy-link ✓, slider value ticks | 5.13, 7 |

## 2. Hard rules

| Rule | Test |
|---|---|
| **LCP:** `h1[data-hero]` painted from first paint as ghost text (opacity 0.55, blur 12px, ED #10), never opacity 0. Display font preloaded with a metric-matched fallback. The canvas is created after first paint | Lighthouse (mobile and desktop presets): LCP element `h1[data-hero]`, LCP ≤ 2.5s, CLS ≤ 0.1 |
| **Nothing heavy on the LCP path.** Before FCP: HTML, CSS, fonts, `facts.json`, `meta.json` only. `counties.json` (directory), the DR-1 layout and the GHLTH lens load after first paint, in parallel | Lighthouse waterfall |
| **Never a mixed frame.** Every rendered frame has exactly one `{measure, type, weighting, values}` tuple (or a black cut frame) | Debug hook `__tissue.frameState()` sampled every frame in a 3s Playwright run across S03b's cut and S04's pull |
| **Absence never lit.** No frame lights a cell whose status ≠ 0 for the frame's tuple | Debug hook plus a pick-buffer readback at 10 frames of a relight to LONELINESS |
| **Circle always.** The rim vertices' radius stays within 0.5px of R at every frame of the reweigh | Debug hook on DR-1 rim vertices |
| **No angular motion.** No rotation transform or angle uniform in `src/tissue` | Grep for `rotate(` and angle uniforms (the fixed 45 deg hatch in the shader is allowlisted) |
| DOM animates only `transform`, `opacity`, `filter` (≤ 14 word spans at once); never layout properties or `backdrop-filter` | DevTools trace: no Layout inside scrubbed frames |
| **One rAF loop** owns Lenis, progress, tweens and the WebGL draw | Grep: one `requestAnimationFrame` site (`src/motion/loop.ts`) |
| No artificial delays, fake progress or spinners | Code review |
| **Draw only when dirty** (progress changed, a transition active, hover changed) | With S07 centred and settled, the frame counter is flat for 2s |

## 3. Token mapping

| Token | Value | Used for |
|---|---|---|
| `--motion-fast` | 200ms | Nav hover, tooltips, **status/caption swaps**, **the type cut (100ms down + 100ms up)**, chip swaps, pill label |
| `--motion-standard` | 350ms | Argument stack, intro completion on input, chapter-jump stage fade, segmented active block, dims, inspector exit, absence hatch fade-in |
| `--motion-panel` | 600ms | **Relight**, the S04 hue turn, numerals, ward relight on a slider step, data entering after load |
| `--motion-card` | 800ms | Story-card settle, G-state moves on a jump, **reweigh in THE SLIDE**, the ward's division and fuse |
| `--motion-scene` | 1200ms | **Scroll-step reweigh**, the S04 light travel, the S08 fuse (the reference's `transform 1.2s cubic-bezier(.33,1,.68,1)`) |
| `--ease-premium` `cubic-bezier(.5,0,0,1)` | | Entrances and departures: cards, nav, inspector, the undivided disc's arrival |
| `--ease-symmetric` `cubic-bezier(.5,0,.5,1)` | | Every scrubbed interpolation (camera), the reweigh's vertex flow, division and fuse |
| `--ease-smooth` `cubic-bezier(.33,1,.68,1)` | | Stepped settles: relight, light travel, numerals, word sharpening |
| `linear` | | Story progress segments, loading percentages |
| `ease-in-out` | | Nav hover only (matches the reference) |

| Directive category | Directive range (ms) | Ours (ms) |
|---|---|---|
| Hover | 120-250 | 120-200 |
| Buttons | 150-300 | 200-350 |
| Panels | 250-600 | 350-600 |
| Charts | 400-1000 | 600-800 |
| Section transitions | 700-1800 | 800-1200 |
| Cinematic | 1000-3000 | 1200, plus the 4.6s composite intro |

Project token overrides (the own accent pair): `--accent-primary: #A47CF6` (violet ramp stop 3, 6.79:1), `--accent-secondary: #66DBC8` (aqua, 12.53:1), `--control-fill: #690DE2` (fill only). No `--orb-*` override (P08 has no orb).

## 4. The scroll engine and the Tissue transition model

Reuse the shared shell (`site/src/motion`, `scroll`, loader, nav) as ported through P01-P07. Do not rebuild it.

**Scroll engine.** Tracks with sticky `100dvh` stages (VISUAL_DESIGN 3.1); progress `p = clamp((scrollY - trackTop) / (trackHeight - innerHeight), 0, 1)` from Lenis, geometry cached and re-measured on resize; only the centred and next scene update; scrubbed functions `s = ease((p - a) / (b - a))` clamped; stepped thresholds with hysteresis ±0.02; Lenis `lerp 0.1` on D, native touch on T/M, off under reduced motion; viewport class from one `matchMedia` source (ED #39).

**The Tissue model** (`src/tissue/`):

- **Mesh** (`mesh.ts`). From DR-1: `V` shared vertices with two positions `p_places`, `p_people` (unit disc, int16 → float), triangle indices grouped by cell (triangle fan from the cell's interior point, so each cell's interior distance-to-seam can be interpolated), per-vertex `seam` class (0 interior, 1 county edge, 2 state edge, 3 rim) and per-vertex `cell` index. State seams are rendered as the gap left by insetting state-edge vertices 1px toward their cell interior in screen space (vertex shader, using a per-vertex inset normal from DR-1), so the absence is real geometry, not a stroke.
- **Uniforms.** `uWeightT` (0 = PLACES, 1 = PEOPLE), camera `(cx, cy, R)` in CSS px and DPR, `uLamp` (centre, falloff), `uDim` (global), `uSelected` (cell index or -1), `uTypeCut` (0..1 black), `uHue` (0 violet, 1 aqua).
- **Data texture.** A 64x50 RGBA8 texture (3,144 texels) per *state*: R = ramp position 0-255 (from DR-3 `decile_pos`), G = status (0/1/2), B = flags (wide_ci, dim class), A = reserved. Two textures, `from` and `to`, plus `uDataT` (0..1). The fragment shader: if either status ≠ 0 the cell is drawn by the absence rule of the *destination* when `uDataT ≥ 0.0` (dark at start), lit only when both statuses are 0; ramp position mixes `from → to` by `uDataT`; colour = `ramp(pos)` sampled from a 256x2 ramp texture (row 0 violet, row 1 aqua), row mixed by `uHue`.
- **Volume and seams in the shader.** Interior distance (interpolated from the fan: 1 at the interior point, 0 at the cell edge) gives `vol = 0.80 + 0.20 * smoothstep(0, 1, d / d10)`; county-edge fragments within 0.5px of a county seam multiply by 0.86; hatch patterns from `gl_FragCoord` (45 deg sparse, cross, -45 deg dense) per VISUAL_DESIGN; lamp multiply.
- **Positions.** `pos = mix(p_places, p_people, ease(uWeightT))` per vertex. If DR-1 supplies a midpoint layout, the path is a quadratic Bézier through it (no fold-over).
- **A transition** is `{kind, from, to, duration, ease}` on one of four channels (`weight`, `data`, `hue`, `cut`), each a scalar uniform. Channels are independent but the scene rules forbid combining `weight` and `cut`, and `data` and `cut`, in one step.
- **Retargeting.** A new target mid-flight starts from the current scalar; for `data`, the current blended ramp positions are baked into a new `from` texture (one 3,144-texel upload, about 0.1ms) before retargeting.
- **The Ward** (`src/ward/`). A precomputed set of equal-area centroidal tessellations of the unit disc for each preset c (DR-7; computed offline like DR-1, or in the client once per c with a 30-iteration raster Lloyd on a 256² grid in a worker, ≤ 40ms, cached). Rendered with the same shader and a per-bed data texture: lit (occupied), lit + hatch (surge increment), dark. Waiting cells are separate instanced squares in a straight row beside the Ward (D: to its right at centre height; M: under it), never on or along the rim.

## 5. Animation specifications

Format: **Trigger**, **Initial → End**, **Duration / Easing**, **Sync**, **Interruption**, **Input**, **Reduced motion**, **Performance**.

### 5.1 S00 intro: "The Division" (4.6s total)

| t (ms) | What happens | Easing |
|---|---|---|
| 0 | Black. Ghost headline (0.55, blur 12px) at top-left; SKIP INTRO visible | |
| 0-300 | Corner labels fade in (300ms) | premium |
| 300-900 | **The undivided disc** at G0: a flat violet (stop 3) disc, hard-edged, opacity 0 → 1 with a scale 0.985 → 1 (600ms). No glow, no gradient other than the lamp | premium |
| 900-1500 | **Regions:** 4 Census-region seams open (state-edge class vertices on region borders inset from 0 to 1px, 600ms) | symmetric |
| 1500-2300 | **States:** the remaining state seams open, staggered by distance from the disc centre of each seam's midpoint (outward, 800ms total, 300ms each) | symmetric |
| 2300-2900 | **Counties:** county seams dip in (600ms), all at once: a fine texture appearing, not a stagger of 3,144 events | smooth |
| 2900-3900 | **Relight:** each cell's light goes from flat stop 3 to its GHLTH crude ramp position, staggered west to east by the cell's Albers longitude (DR-1 field), 600ms per cell over a 1,000ms window. Status 2 cells (KY, PA) go dark at their stagger time, then their hatch fades in over 350ms; the ledger's not-in-release line counts up in the same window | smooth |
| 3900-4300 | Rim bloom fades in (static 1/4-res canvas, 400ms). Headline sharpens word by word (blur 12 → 0, opacity 0.55 → 1, 60ms stagger) | smooth |
| 4300-4600 | Chip, ledger and nav enter (300ms) | premium |

- **Sync:** timed. **Interruption:** SKIP, Esc, any wheel/touch/key scroll completes to the end state in 350ms (all channels jump to 1 with a 350ms smooth ease). **Reduced motion:** the end state at once. **Performance:** at most 3 uniforms change per frame; no per-frame texture upload except the one relight `from`/`to` pair.
- **If data is late** (VISUAL_DESIGN S00 States): the timeline pauses at 900ms (undivided disc) and resumes on arrival within 6s; after 6s the end state fades in (350ms).

### 5.2 Word blur reveal (S00 headline, S01 statement, S08 paragraph, statement swaps)

Words are spans; each goes from opacity 0.55 + blur 12px to 1 + 0. Scrubbed in S01 and S08 (each word owns a 1/n slice of the reveal window, `smooth` within its slice); timed 60ms stagger in S00. At most 14 spans animate at once. A statement swap in a stepped scene blurs out (200ms) then reveals the next (350ms).

### 5.3 Camera moves (G0 → G1 → G2, G4, G5, and back)

`c` linear, `R` log-space, `ease = symmetric`. Scrubbed where the scene table says so (S01 0-0.4, S08 0-0.35); otherwise 800ms on chapter-entry steps. Camera is uniforms only: no geometry rebuild. The state labels (DOM) re-place on the same frame from the camera and DR-1 label points (either layout, mixed by `uWeightT`).

### 5.4 Story-card choreography (S02)

The shared deck: the first card rises from below (800ms premium), then the row translates with scroll (scrubbed) so each card centres in turn; the active progress segment fills linearly across its card's scroll slice; the disc holds at G1 at 20%.

### 5.5 Relight (S03a steps, THE SLIDE measure change, S06 step 1)

- **Trigger:** a measure threshold or MEASURE change.
- **Initial → End:** `from` texture = current; `to` = new lens. `uDataT` 0 → 1.
- **Duration / Easing:** 600ms smooth. Absences: cells entering status ≠ 0 go dark at t 0 and fade their hatch in 0-350ms; cells leaving absence light from black over the full 600ms.
- **Sync:** stepped. **Interruption:** retarget (bake current into `from`). **Input:** none captured.
- **Readouts:** ledger, legend and caption swap at t 0 (status before shape) with numerals tweening 600ms.
- **Reduced motion:** instant. **Performance:** one texture upload; GPU only.

### 5.6 The type cut (S03b step 2, S05 TYPE, THE SLIDE TYPE)

- `uTypeCut` 0 → 1 (100ms, linear) to full black for the disc only (DOM stays), swap `from`/`to` data textures at black, caption/chip/type label swap at black, `uTypeCut` 1 → 0 (100ms). Never `uDataT` interpolation between types.
- **Interruption:** a second toggle during the cut completes the first, then cuts again.
- **Reduced motion:** instant swap (no black frame).

### 5.7 Reweigh (S03b step 1, THE SLIDE WEIGHT, transitions out of S03b/S04/S05)

- **Trigger:** threshold or WEIGHT. **Initial → End:** `uWeightT` 1 → 0 (PEOPLE → PLACES) or reverse.
- **Duration / Easing:** 1200ms symmetric on scroll steps; 800ms in THE SLIDE.
- **Caption:** `AREA = ADULTS` ↔ `AREA = ONE COUNTY EACH` swaps at t 0.5 (200ms crossfade). State labels follow their mixed label points. Hover and picking are disabled while `0 < t < 1` (no value in transit; the pick buffer is stale).
- **Guard:** if TYPE is AGE-ADJUSTED and the target is PEOPLE, the cut to CRUDE runs first (5.6), then the reweigh.
- **Reduced motion:** a cut (100ms black).

### 5.8 The pull (S04 step 2, THE SLIDE VALUES)

Two phases, never merged:
1. **Hue turn** (600ms smooth): `uHue` 0 → 1 with data unchanged. Because the ramps are luminance-matched, nothing appears to change value; the caption and chip change to `DERIVED · EMPIRICAL-BAYES SMOOTHED` at t 0.
2. **Light travel** (1200ms smooth): `uDataT` from raw positions to smoothed positions (both against the RAW deciles, DR-3).

Return SMOOTHED → RAW: travel back first, then hue. **Interruption:** retarget within the current phase. **Reduced motion:** two static discs side by side.

### 5.9 Agreement (S05)

Entering S05: relight to the agreement texture (two levels) in 600ms; pair changes relight in 600ms; TYPE changes cut (5.6). The rho numeral tweens 600ms; the caveat block never animates (always present).

### 5.10 The Ward (S06 steps 3-4, THE SLIDE calculator)

- **Formation** (step 3): the Tissue dims to 12% (350ms); the Ward appears at G4 as an undivided disc (300ms), divides into c cells (seams dip, 500ms), then cells light in bed-index order up to `round(occupancy x c)` over 600ms; the surge increment lights with its hatch (350ms); waiting cells appear in the straight row one by one, left to right (40ms each, max 20 drawn, then `+n` text).
- **Slider change:** the number of lit cells steps to the new value (cells beyond the change light or darken, 600ms smooth across the changed range); readouts tween 600ms. Status line swaps first (200ms) to `UNSTABLE QUEUE` when ρ ≥ 1: the waiting row stops at 20 cells and holds; the readouts print `NO FINITE WAIT`.
- **Exit:** the Ward fuses (seams close 500ms) and fades (300ms) as the Tissue returns to 100% (800ms).
- **Reduced motion:** instant states.

### 5.11 Argument stack (S07)

Shared component: objection card enters from below-left (350ms ease-in-out, the reference's `all .35s`), answer card follows offset (+24, +16) after 150ms; older exchanges dim to 50% and scale 0.96 and recede up-left; M shows only the latest, older as 8px slivers.

### 5.12 Closing: divide again (S08)

- p 0-0.35 scrubbed camera to G0 and scrim rise; 0.35-0.65 scrubbed paragraph reveal.
- p 0.70 stepped, once per down-crossing: **fuse** (county seams close 400ms, state seams close 400ms, region seams close 400ms: the 5.1 division reversed, 1.2s symmetric), hold 400ms as one undivided disc (absent territories fused into one dark hatched void, still dark), then **divide** in the 5.1 cadence (900-2900ms segment, 2.0s) and **relight** on the visitor's tuple (1.0s), rim bloom in.
- Up-crossing p 0.70: jump to the divided, lit state (no reverse animation).
- **Reduced motion:** the static G0 disc on the visitor's tuple.

### 5.13 Component microinteractions

| Component | Motion |
|---|---|
| Segmented switch (WEIGHT, TYPE, VALUES) | Active `#690DE2` block slides (Motion `layoutId`, 350ms premium); disabled option 50% with hatch and tooltip; no hover motion when disabled |
| MEASURE listbox | Opens upward on the rail (350ms premium); options grouped by category; the current measure's row carries its year and coverage count |
| Slider | Thumb is a 14px white square; value label above it updates every input event (no tween); ward responds per 5.10 |
| Cell hover (D) | At pointer rest 100ms: other cells dim to 70% (200ms), tooltip (mono 12px, `#161616`, radius 8) with name, value and TYPE; no movement |
| Selected cell | 1px white inner edge on the cell (shader, `uSelected`), others to 55% (350ms) |
| Inspector | Slides in from right on D (350ms premium), bottom sheet on T/M (spring, damping 1.0); interval bar draws its line (200ms) then places the square |
| FIND | Native `datalist`; on select, camera eases so the cell is in the inner 60% of the disc's visible part (800ms symmetric), then selects |
| Chips | Hover: background `#ffffff1a` → `#ffffff26` (200ms) |
| RESET | Controls tween to defaults (350ms) then one transition; label `RESET ✓` for 1.2s (`aria-live`) |

## 6. Navigation, chapter jumps, interruption

### 6.1 Nav

Bottom bar (D) with the 9 labels; active block white with black text, moving by `layoutId` (200ms); hover background to white (200ms ease-in-out, reference). T/M: MENU pill showing the current section name (label crossfade 200ms); tap expands the blurred list upward (300ms premium); the icon morphs from `=` to a dash.

### 6.2 Direct chapter jumps: instant, with a stage fade

As observed on the reference (an immediate jump, no smooth scroll): the stage fades to black (175ms), scrollY jumps to the chapter's landing progress, the scene renders its landing state directly (all channels at their landing values, no transitions), the stage fades in (175ms). Landing progress per scene: S03a 0.12 (GHLTH), S03b 0.10 post-reweigh, S04 0.10, S05 0.12, S06 0.08, others 0. The URL hash updates; focus moves to the scene heading.

### 6.3 Scroll interruption

- Reverse scroll through a stepped threshold runs the inverse transition (hysteresis prevents flicker).
- Rapid flings: if two thresholds are crossed within one transition, the later target wins (retarget); intermediate states are skipped, never queued.
- A nav jump mid-transition completes all channels instantly before the stage fade.
- Touch: no control captures vertical pan; sliders use `touch-action: pan-y` on their track and a horizontal-intent threshold of 8px.

## 7. Operational state motion

| State | Motion |
|---|---|
| **Initial** | The disc silhouette at 8% white (from the layout file), no light. No shimmer |
| **Loading** | `LOADING {FILE} · {n}%` with real byte progress (jumps, no tween); fades in (200ms) only if loading lasts ≥ 150ms |
| **Ready** | The scene's own transition runs (relight from the silhouette: 600ms) |
| **Empty** | Cells dim to 20% (350ms); the empty copy fades in (350ms); controls stay live |
| **Error** | The loading line crossfades (200ms) to `COULD NOT LOAD {FILE} ({reason})` in `--state-error` plus RETRY; no shake; the last good state stays |
| **Retry** | The same fetch re-runs; button shows `RETRYING`, a second failure adds `(ATTEMPT 2)` |
| **Fallback** | Erlang-C self-check failure: readouts crossfade to `PRECOMPUTED · PYTHON` (200ms), sliders snap to curve points (350ms) |
| **Disabled** | 50% white plus hatch, `aria-disabled`, tooltip with the reason; no hover motion |
| **Reset** | 5.13 |

## 8. Reduced motion

Triggered by `prefers-reduced-motion: reduce` or the MOTION OFF toggle. Tokens zero durations and blur. In addition:

1. The intro shows its end state at once; REPLAY plays the 0ms version.
2. Lenis is off; native scroll.
3. **Pinned tracks become normal flow:**

| Scene | Static rendering |
|---|---|
| S01 | Statement, disc at G1, cards |
| S02 | 4 cards stacked |
| S03a | 4 static discs (the featured measures) in a row (D), 2x2 (T), stacked (M), plus the live MEASURE control on a fifth |
| S03b | 3 static discs (PEOPLE crude, PLACES crude, PLACES age-adjusted), each captioned |
| S04 | RAW and SMOOTHED side by side, then the shrinkage view; the toggle works instantly |
| S05 | 3 static agreement discs with their rho lines and caveats |
| S06 | Beds disc, the week strip, and the Ward with live sliders (instant) |
| S07 | Vertical list |
| THE SLIDE | Fully functional, instant |
| S08 | Static G0 disc on the visitor's tuple, links |

4. No blur, no word reveals, no division, no fuse, no light travel, no rim bloom fade.

**Tests (`reducedMotion: 'reduce'`):** document height below the pinned height; no sticky inside scenes; frame counter stable at idle; every control changes the visible state.

## 9. Performance budgets and rendering

### 9.1 Rendering decisions

**Raw WebGL2, one mesh, one draw call for the Tissue; Canvas2D fallback.**

| Option | Cost | Verdict |
|---|---|---|
| R3F + three.js (MASTER_PLAN default) | About 150-180 KB gz for a flat 2D mesh | Rejected: nothing is 3D (ED #19, #24 precedent) |
| Canvas2D only | 3,144 paths with per-cell volume gradients; a reweigh rebuilds every path every frame (about 3,144 x ~20 vertices) and gradients per cell are prohibitive | Fallback only: flat fills, lamp gradient as one overlay, no per-cell volume, hatches as `CanvasPattern`. Measured before acceptance |
| SVG | 3,144 path `d` updates per frame during a reweigh | Rejected for the stage; kept for S02 and S07 mini-visuals |
| **Raw WebGL2** | One VBO (two positions + attributes per vertex), one IBO, two 3,144-texel data textures, one 256x2 ramp texture; the vertex blend and every visual rule in two small shaders | **Chosen** (precedent ED #19 P03, #24 P05) |

- **Draw calls:** Tissue 1, Ward 1, waiting quads 1 (instanced), pick pass 1 (on demand, 1/2 res).
- **Bloom:** a static 1/4-res canvas copied from the WebGL frame after the S00/S08 settle, CSS `filter: blur(24px)` at 22% under the stage. Never per frame.
- **Context loss:** on `webglcontextlost`, switch to Canvas2D at the current state; on restore, rebuild buffers.
- **Ward tessellations:** computed once per c (worker or DR-7) and cached.

### 9.2 Budgets

| Item | Desktop D | Tablet T / Mobile M | LOW tier |
|---|---|---|---|
| Frame budget | 16.7ms (60fps); JS ≤ 3ms | 33ms (30fps); JS ≤ 6ms | same targets |
| DPR cap | 2 | 1.5 | 1 |
| Vertices | DR-1 shared array, target ≤ 70,000 (about 22 per county) | same | same |
| Triangles | ≤ 70,000 | same | same |
| Texture uploads per transition | ≤ 2 x 12.6 KB | same | same |
| Reweigh | 1200 / 800ms, GPU-only | same | 600ms |
| Relight | 600ms | same | 300ms |
| Pick pass | ≤ 2ms, on pointer rest only | ≤ 4ms | same |
| Bloom | once per settle, ≤ 3ms | ≤ 6ms | off |

- **Tier detection:** median frame time over the first 60 frames after the intro; above 22ms (D) or 40ms (M) means LOW (`window.__healthQuality`); `?quality=low|high` forces it.
- **Measured, not claimed.** FPS, LCP, TBT and transition frame times come only from real runs (Lighthouse desktop and mobile presets, a Playwright trace with frame pacing on a stated device, the evidence harness). The numbers above are budgets, not measurements.

### 9.3 Loading budget (Lighthouse perf 90+, LCP ≤ 2.5s, CLS ≤ 0.1)

| Resource | Budget (gz) | When |
|---|---|---|
| HTML + critical CSS | ≤ 25 KB | first paint |
| Main JS (React, shell, loop, Lenis, Motion lazy core, tissue mesh/shaders, Erlang-C) | ≤ 150 KB | deferred module |
| Fonts (Latin subset, ED #30) | about 39-172 KB per the shared decision | first paint |
| `facts`, `meta` | ≤ 15 KB | parallel with JS |
| `counties.json` (directory) | ≤ 120 KB | after first paint (inspector and labels; the disc can light before it) |
| DR-1 layout | ≤ 200 KB | after first paint, starts the S00 division |
| DR-3 GHLTH lens | ≤ 25 KB | after first paint |
| Other lenses | ≤ 25 KB each | on demand (prefetch the S03a set at idle after S00) |
| `measures`, `correlations` | ≤ 60 KB | S02 / S05 entry, prefetch at idle |
| `states`, `capacity_model`, DR-10 strip | ≤ 80 KB | S06 entry, prefetch at S05 p > 0.5 |
| `estimates/*`, `boundaries`, `capacity_test_vectors` | never on the page (CI and the data-table view only) | n/a |

## 10. Technical stack recommendation

| Layer | Choice | Reason |
|---|---|---|
| App | React 18 + TypeScript strict + Vite, the shared shell | Program standard |
| Styles | `tokens.css` + CSS Modules; overrides in section 3 | Tokens own the language |
| Scroll | Lenis plus the one rAF loop | Same as P01-P07 |
| GSAP | Not used | The intro is a keyframe table on the shared tween |
| Component motion | Motion (`motion/react`, `LazyMotion` + `domAnimation`) | Active blocks, inspector, sheets |
| Stage | `src/tissue/` (`mesh.ts` DR-1 decode, `gl.ts` program and buffers, `shaders/tissue.vert|frag`, `channels.ts` weight/data/hue/cut transitions with retargeting, `pick.ts`, `fallback2d.ts`), `src/ward/` (`tessellate.worker.ts`, `ward.ts`) | 4, 9.1 |
| Models | Pure functions with Vitest parity: `erlang.ts` against every `capacity_test_vectors` vector; `ramp.ts` (decile position, luminance-matched ramps; a test asserts per-stop contrast equality within 0.05); `selectors.ts` (cross-filter invariants); `agreement.ts` against DR-8 counts | |
| Data | `fetch` with stream progress, hand-written type guards from the JSON Schemas, base64 typed-array decode for DR-1 and DR-3 | Validation at the trust boundary |

## 11. Motion test plan

Playwright against `npm run build && npm run preview` at D, T and M.

1. **Intro.** SKIP visible at 100ms; nav within 400ms of a click; a wheel at 1s completes within 400ms; same-session reload starts at the end state; reduced motion shows the end state in the first screenshot.
2. **LCP and CLS.** LCP element `h1[data-hero]`, LCP ≤ 2.5s, CLS ≤ 0.1; only `facts` and `meta` precede FCP.
3. **Track release.** At each scene's end + 10px the next heading is in view.
4. **Reverse and rapid.** Fling S01 → S06 and back: final frames match a direct load (diff < 0.5%); S03b at p 0.50 shows the same state forward and backward.
5. **Chapter jumps.** For each nav item: scrollY within 2px of the landing progress within 200ms; hash updates; back/forward; focus on the heading.
6. **Resize mid-scene.** At S03b p 0.50, resize 1440 → 390: scene and p preserved ±0.01, G-state matches the M table, no console errors.
7. **Never a mixed frame; absence never lit.** The frame-state hook through S03b's cut and S04's pull (every frame); pick-buffer readback during a relight to LONELINESS: zero lit status-2 cells in any frame.
8. **Area rule.** Debug hook at the S00 end (PEOPLE) and S03b p 0.12 (PLACES): Σ cell areas = π R² (1e-6), each cell within DR-1's tolerance; rim radius within 0.5px of R at 10 sampled reweigh frames.
9. **Luminance match.** WebGL readback of a uniform-value test texture through both ramp rows: per-stop luminance equal within 1/255.
10. **The Ward.** All `capacity_test_vectors` in Vitest and in the browser bundle (Playwright evaluates `erlang.ts` in page); unstable state at ρ ≥ 1 shows no finite wait; lit bed cells = `round(occupancy x c)`.
11. **Touch safety.** On M, a vertical swipe starting on the disc scrolls the page; sliders do not capture vertical pan.
12. **Reduced motion.** No sticky in scenes, no animated filter, stable frame counter, every control works.
13. **Pause offscreen.** With S07 settled, the frame counter is flat for 2s.
14. **Giant geometry.** At the S00 end and S08 p 0.75, at D, T and M: R ≥ G0 R; disc-edge pixels found outside every scrim (D left arc, T left arc, M top arc); the headline's bounding box is in the top 35% of the frame on D and T (criterion 22).
15. **Distinctness and the P03 watch item (QA evidence).** The evidence harness writes `artifacts/evidence/<stage>/p01-p08-open-close.png`: S00 frames (0.9s, 2.3s, 3.9s, end) and S08 frames (p 0.3, 0.75, 0.9) of all eight sites at D and M, 240px tiles, plus **real P08 S03b G2 frames next to the real P03 S00 end frame in colour and greyscale**. An independent QA reviewer confirms no P08 frame shows: a stroked ring; nodes or ticks on a circumference; chords; wedges or spokes; a smooth glow disc; a small orb; square cells, a grid or a limb; dots or grains; bars or a horizontal cut; traces under a lens; convex treemap territories; round bubble cells; a US-silhouette choropleth; drawn county lines. The design-time version is `design/sketches/distinctness-sheet.png`.
16. **Frame pacing** (evidence harness). Scroll recordings at D and M report p50/p95 frame times on a stated device and browser for the S00 division, one S03a relight, the S03b reweigh, the S04 pull and a Ward slider drag. Recorded, never estimated.
