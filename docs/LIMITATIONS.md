# Limitations

- **PLACES is model-based.** The values are small-area model estimates from BRFSS and ACS inputs, not counts. Verbatim from the source: "Because the small area model cannot detect effects due to local interventions, users are cautioned against using these estimates for program or policy evaluations."
- **No 2023 estimates for Pennsylvania and Kentucky** (187 counties) and only 39 states and DC for the social-needs measures. These cells are "not published", not zero and not imputed.
- **Suppression:** Loving County, TX (population 43) is suppressed for all 33 measures x 2 types.
- **EB smoothing is a second smoothing** with a normal approximation to the intervals and a state-mean prior without covariates. It can over-shrink genuine extremes (Starr County, TX uninsured rate moves 21.6 points). It is DERIVED and shown beside the raw value.
- **Roll-ups** weight by adults 18+, approximate for subgroup measures; the age-adjusted roll-up is not a state age adjustment. The national check against PLACES's US row differs by up to 2.5 pp.
- **Beds:** CMS certification totals (`BED_CNT`), not staffed or available beds. Beds are by hospital location, not patient residence. Connecticut county beds are not assignable (legacy county codes in POS vs planning regions); 3,038 beds in 14 hospitals have no county code and 131 beds in 8 hospitals carry stale Alaska codes; all remain in state totals. Federal (VA, military) hospitals are in POS with no subtype; completeness is not claimed. 116 street addresses host more than one active provider number (73,212 beds), so a small overcount from distinct-part units is possible. The data dictionary is the MAR23 edition. No hospital service areas or travel times.
- **NHSN** covers acute care and critical access hospitals at state level, with reporting regimes that change in 2024 (voluntary May to October 2024). Totals in that window fall because fewer hospitals reported (California -35.8% between 2024-04-27 and 2024-10-26).
- **POS vs NHSN** beds are different concepts (median ratio 1.68).
- **Erlang-C is a teaching model:** Poisson arrivals, exponential stays, one pooled queue, user-set occupancy and length of stay. It is not a forecast of any hospital, county or person, and gives no individual advice.
- **Correlations** are ecological, not causal, and inflated by shared model inputs.
- **Not covered:** County Health Rankings (excluded, all rights reserved), ACS (needs a key), Puerto Rico and territories, mortality, quality, cost.
- **Licences:** Census PEP and boundary licence statements were not retrieved; POS licence comes from the CMS catalog entry.
