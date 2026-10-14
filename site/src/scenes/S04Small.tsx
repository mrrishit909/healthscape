import { Track } from "../scroll/Track";
import { HonestyChip } from "../components/HonestyChip";
import { Radio } from "../components/Radio";
import { WordReveal } from "../components/WordReveal";
import { setView, DEFAULT_VIEW } from "../app/view";
import type { SceneDef } from "../app/scenes";
import { Caption, Column, Legend, Lower, SourceFoot, useSteps } from "./common";
import { useMeasureView } from "./useMeasure";
import { useData } from "../app/data";
import { classOf } from "../app/geometry";

/** the measure with the most wide-interval counties (crude): S04 needs wide intervals to show; GHLTH has none */
export function wideMeasure(measures: { id: string; wide_ci: { crude: number } }[]): string {
  return measures.reduce((b, m) => (m.wide_ci.crude > b.wide_ci.crude ? m : b), measures[0]!).id;
}

/** S04 Transformation: small places, pulled in. Wide intervals, RAW to SMOOTHED, who moved. */
export function S04Small({ def }: { def: SceneDef }) {
  const ds = useData();
  const target = ds.status === "ready" ? wideMeasure(ds.data.measures) : "GHLTH";
  const { v, d, m, pair } = useMeasureView();
  useSteps(def.id, [0.1, 0.4, 0.72, 0.96], (s) => {
    const base = { ...DEFAULT_VIEW, measure: target, weight: "PLACES" as const };
    if (s === 0 || s >= 4) setView({ ...base, weight: "PEOPLE" });
    else if (s === 1) setView({ ...base, dim: { kind: "wide" } });
    else if (s === 2) setView({ ...base, values: "smoothed" });
    else setView({ ...base, values: "smoothed", dim: { kind: "shrink" } });
  });
  const wide = m?.wide_ci.crude ?? 0;
  const eb = m?.eb.crude;
  const smoothed = v.values === "smoothed";
  const mobile = typeof document !== "undefined" && classOf(document.documentElement.clientWidth) === "M";
  const line = v.dim.kind === "wide"
    ? `${wide} COUNTIES WITH WIDE INTERVALS · MEDIAN WIDTH ${m?.ci_width_median.crude} PTS · WIDE = OVER ${d?.meta.thresholds.wide_ci_factor}X THE MEDIAN`
    : v.dim.kind === "shrink" && eb
      ? `MEAN SHRINKAGE ${eb.mean_shrinkage.toFixed(2)} · LARGEST ${eb.max_shrinkage.toFixed(2)}`
      : smoothed ? "EMPIRICAL-BAYES SMOOTHED · DERIVED · BESIDE THE RAW VALUE, NEVER INSTEAD" : `${wide} WIDE-INTERVAL COUNTIES ON THIS MEASURE: HATCHED, STILL SHOWN`;
  return (
    <Track id={def.id} height={def.track} landing={def.landing} className="scene scene-small">
      <Column>
        <p className="scene-kicker">RAW VS SMOOTHED · WIDE INTERVALS</p>
        <WordReveal text="Small places, pulled in." as="h2" className="serif scene-title" mode={{ kind: "scrub", track: def.id, from: 0.0, to: 0.1 }} id={`${def.id}-title`} tabIndex={-1} data-scene-heading />
        <Radio<"raw" | "smoothed"> label="VALUES" value={v.values} options={["raw", "smoothed"] as const} render={(x) => (x === "raw" ? "RAW" : "SMOOTHED")}
          onChange={(x) => setView({ values: x, dim: x === "raw" && v.dim.kind === "shrink" ? { kind: "none" } : v.dim })} asSelect={mobile} />
        <Lower>
        {m ? <Caption m={m} type="crude" weight={v.weight} smoothed={smoothed} /> : null}
        <p className="ledger-line mono-label">{line}</p>
        {smoothed && d ? <p className="mono-label caveat">{d.meta.caveats.second_smoothing!.toUpperCase()}</p> : null}
        {pair ? <Legend knots={pair.knots.crude} smoothed={smoothed} /> : null}
        {smoothed ? <HonestyChip tag="DERIVED" detail="EB-SMOOTHED · SECOND SMOOTHING" /> : <HonestyChip tag="OBSERVED" detail="MODEL-BASED ESTIMATE" />}
        <SourceFoot />
        </Lower>
      </Column>
    </Track>
  );
}
