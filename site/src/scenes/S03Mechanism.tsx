import { Track } from "../scroll/Track";
import { HonestyChip } from "../components/HonestyChip";
import { Radio } from "../components/Radio";
import { WordReveal } from "../components/WordReveal";
import { setView, DEFAULT_VIEW, typeAllowed, withWeight, type DType } from "../app/view";
import type { SceneDef } from "../app/scenes";
import { Caption, Column, Legend, Lower, SourceFoot, TYPE_NAME, useSteps } from "./common";
import { useMeasureView } from "./useMeasure";
import { ledgerCounts } from "../graphics/cells";
import { classOf } from "../app/geometry";

const fmtInt = (n: number) => n.toLocaleString("en-US");

/** S03a Mechanism I: where the people are (4 stepped measures; MEASURE is visitor-set at any p). */
export function S03aPeople({ def }: { def: SceneDef }) {
  const { v, d, m, pair } = useMeasureView();
  const featured = (d?.facts.records.featured_measures?.value as string[] | undefined) ?? ["GHLTH", "DEPRESSION", "DIABETES", "LONELINESS"];
  useSteps(def.id, [0.12, 0.36, 0.6, 0.84, 0.94], (s) => {
    const idx = s >= 5 ? 0 : Math.min(3, Math.max(0, s - 1));
    setView({ ...DEFAULT_VIEW, measure: featured[idx]!, selected: null });
  });
  const L = pair ? ledgerCounts(pair[v.type]) : null;
  const dist = m?.distribution[v.type as "crude"];
  const short = (id: string) => d?.measures.find((x) => x.id === id)?.short_label ?? id;
  const mobile = typeof document !== "undefined" && classOf(document.documentElement.clientWidth) === "M";
  return (
    <Track id={def.id} height={def.track} landing={def.landing} className="scene scene-people">
      <Column>
        <p className="scene-kicker">AREA = ADULTS · CRUDE PREVALENCE · ONE MEASURE AT A TIME</p>
        <WordReveal text="Where the people are." as="h2" className="serif scene-title" mode={{ kind: "scrub", track: def.id, from: 0.0, to: 0.12 }} id={`${def.id}-title`} tabIndex={-1} data-scene-heading />
        <Radio<string> label="MEASURE" value={v.measure} options={featured} render={short} onChange={(id) => setView({ measure: id })} asSelect={mobile} />
        <Lower>
        {m && d ? <Caption m={m} type="crude" weight="PEOPLE" /> : null}
        {m && dist && L ? (
          <p className="ledger-line mono-label">
            {v.measure === "LONELINESS" ? <>SOCIAL-NEEDS MEASURE: {fmtInt(L.notPublished)} COUNTIES NOT IN THIS RELEASE ({m.states_not_published.length} STATES) · </> : null}
            MEDIAN {dist.deciles[4]}% · RANGE {dist.min}-{dist.max}% · {fmtInt(L.published)} OF {fmtInt(d!.counties.n)} PUBLISHED
          </p>
        ) : null}
        {pair ? <Legend knots={pair.knots.crude} /> : null}
        <HonestyChip tag="OBSERVED" detail="MODEL-BASED ESTIMATE · CRUDE" />
        <SourceFoot />
        </Lower>
      </Column>
    </Track>
  );
}

/** S03b Mechanism II: every county counts once. Reweigh, the type cut, and where age mattered most. */
export function S03bPlaces({ def }: { def: SceneDef }) {
  const { v, d, m, pair } = useMeasureView();
  useSteps(def.id, [0.1, 0.4, 0.7, 0.96], (s) => {
    const base = { ...DEFAULT_VIEW, measure: "GHLTH" };
    if (s === 0 || s >= 4) setView(base);
    else if (s === 1) setView({ ...base, weight: "PLACES" });
    else if (s === 2) setView({ ...base, weight: "PLACES", type: "age_adjusted" });
    else setView({ ...base, weight: "PLACES", type: "age_adjusted", dim: { kind: "movers" } });
  });
  const topN = d?.facts.facts.top_n_half_adults?.value;
  const mv = d?.facts.records.rank_movers_ghlth?.value as { n: number; pattern: string; top_state: string; top_state_count: number } | undefined;
  const ledger = v.dim.kind === "movers" && mv
    ? `${mv.n} COUNTIES MOVE MOST WHEN AGE IS TAKEN OUT, MOSTLY ${mv.pattern.toUpperCase()}`
    : v.type === "age_adjusted"
      ? "AGE-ADJUSTED: AS IF EVERY COUNTY HAD THE SAME AGE MIX. USE IT TO COMPARE PLACES."
      : v.weight === "PLACES" && topN
        ? `IN PEOPLE, ${fmtInt(Number(topN))} COUNTIES HOLD HALF THE DISC. IN PLACES, THEY ARE ${fmtInt(Number(topN))} CELLS OF ${fmtInt(d!.counties.n)}.`
        : "AREA = ADULTS. EVERY COUNTY IS DRAWN AS BIG AS ITS PEOPLE.";
  const mobile = typeof document !== "undefined" && classOf(document.documentElement.clientWidth) === "M";
  return (
    <Track id={def.id} height={def.track} landing={def.landing} className="scene scene-places">
      <Column>
        <p className="scene-kicker">WEIGHT · TYPE · WHERE AGE MATTERED</p>
        <WordReveal text="Every county counts once." as="h2" className="serif scene-title" mode={{ kind: "scrub", track: def.id, from: 0.0, to: 0.1 }} id={`${def.id}-title`} tabIndex={-1} data-scene-heading />
        <div className="ctl-row">
          <Radio<"PEOPLE" | "PLACES"> label="WEIGHT" value={v.weight} options={["PEOPLE", "PLACES"] as const} onChange={(w) => setView(withWeight(v, w))} asSelect={mobile} />
          <Radio<DType> label="TYPE" value={v.type} options={["crude", "age_adjusted"] as const} render={(t) => TYPE_NAME[t]}
            disabled={(t) => (typeAllowed(v.weight, t) ? null : "COUNTS OF PEOPLE USE CRUDE PREVALENCE ONLY")} onChange={(t) => setView({ type: t })} asSelect={mobile} />
        </div>
        <Lower>
        {m ? <Caption m={m} type={v.type} weight={v.weight} /> : null}
        <p className="ledger-line mono-label">{ledger}</p>
        {v.weight === "PEOPLE" && v.type === "crude" ? <p className="mono-label note-line">AGE-ADJUSTED IS OFF IN PEOPLE: COUNTS OF PEOPLE USE CRUDE PREVALENCE ONLY.</p> : null}
        {pair ? <Legend knots={pair.knots[v.type]} /> : null}
        <HonestyChip tag="OBSERVED" detail={`MODEL-BASED ESTIMATE · ${TYPE_NAME[v.type]}`} />
        {v.dim.kind === "movers" ? <HonestyChip tag="DERIVED" detail="RANK CHANGE, NOT VALUE CHANGE" /> : null}
        <SourceFoot />
        </Lower>
      </Column>
    </Track>
  );
}
