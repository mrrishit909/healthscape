# Problem: the geography of wellbeing

## Question
How does reported health vary across the 3,144 US counties and county equivalents in the 50 states and DC, how reliable is each number, and how does hospital bed capacity sit against that map? The site lets a visitor change the lens (measure, crude vs age-adjusted, raw vs smoothed), see which counties are too small to trust, and run a transparent queueing scenario on hospital beds.

## Who it is for
A curious non-specialist reader and a portfolio reviewer. It is an explorer of public data, not a decision tool. There is no individual advice anywhere: nothing here says what a person should do about their health or where to seek care.

## What the data engine does (and why it is more than a map)
1. **Multi-source reconciliation.** CDC PLACES county estimates, Census population estimates, CMS hospital records and CDC NHSN state capacity are joined on 5-digit county FIPS or state, with every join, drop and gap counted in a ledger.
2. **Typed rates.** PLACES publishes each measure twice: crude and age-adjusted prevalence. They answer different questions and are stored under separate keys. A guard raises if code ever mixes them (same idea as the PPP vs nominal guard in project 05).
3. **Uncertainty first.** PLACES values are model-based small-area estimates with 95% confidence limits. Suppression is kept as a flag and never imputed. Small-population and wide-interval counties are flagged. An empirical-Bayes (EB) smoothed estimate is published alongside the raw one, tagged DERIVED, never replacing it.
4. **Roll-ups that reconcile.** County values roll up to states with a population weight, with coverage shares, and the national roll-up is compared with PLACES's own US row.
5. **Capacity.** Hospital beds per 1,000 residents at county level (CMS Provider of Services) and state level, cross-checked against CDC NHSN occupancy. A closed-form Erlang-C (M/M/c) scenario shows how waiting grows as occupancy approaches 100%. It is labelled SIMULATED, ships with a Python reference and browser parity vectors, and is a teaching model, not a forecast.
6. **Correlations between measures** across counties (Spearman, pairwise complete, n reported), with "not causal" copy attached.

## Out of scope in v1
County Health Rankings (all rights reserved, excluded). ACS (needs an API key). Hospital service areas and drive times. Mortality, cost, quality ratings. Any forecast of real health outcomes. Individual risk. Puerto Rico and territories (PLACES does not cover them).

## Success criteria
Every published number traces to a raw file hash. Every artifact validates against its JSON Schema. Every claim in site copy comes from `facts.json`. Reconciliation checks are labelled exact or approximate and all pass, or fail loudly in the ledger. The Erlang-C browser port can reproduce `capacity_test_vectors.json`.
