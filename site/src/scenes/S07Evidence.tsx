import { useState } from "react";
import { Track } from "../scroll/Track";
import { HonestyChip } from "../components/HonestyChip";
import { useArtifact } from "../data/useArtifact";
import { CORR, CAPACITY } from "../app/artifacts";
import { useData } from "../app/data";
import { setView, DEFAULT_VIEW } from "../app/view";
import type { SceneDef } from "../app/scenes";
import { SourceFoot, useSteps } from "./common";

/** S07 Evidence: the argument stack, seven objections and answers (VISUAL_DESIGN S07). */
export function S07Evidence({ def }: { def: SceneDef }) {
  const ds = useData();
  const d = ds.status === "ready" ? ds.data : null;
  const [corr] = useArtifact(CORR);
  const [cap] = useArtifact(CAPACITY);
  const [n, setN] = useState(1);
  useSteps(def.id, [0.1, 0.24, 0.38, 0.52, 0.66, 0.8, 0.92], (s) => { setN(Math.max(1, s)); setView({ ...DEFAULT_VIEW }); });
  const hero = d?.facts.records.hero_county?.value as { name: string; state: string; crude: number; crude_low: number; crude_high: number; age_adjusted: number } | undefined;
  const c = corr.status === "ready" ? corr.data : null;
  const cp = cap.status === "ready" ? cap.data : null;
  const ex = d && hero ? [
    { q: "DID CDC COUNT THESE PEOPLE?", a: <>NO. A SURVEY PLUS A SMALL-AREA MODEL; EVERY COUNTY VALUE IS AN ESTIMATE WITH AN INTERVAL.<br /><span className="num-s">{hero.name.toUpperCase()}, {hero.state}: {hero.crude}% ({hero.crude_low}-{hero.crude_high}%, 95%)</span></>, tag: <HonestyChip tag="OBSERVED" detail="MODEL-BASED ESTIMATE" /> },
    { q: "WHY ARE KENTUCKY AND PENNSYLVANIA DARK?", a: <>THEY ARE NOT IN THIS RELEASE FOR THE 2023 MEASURES: {d.ledger.notPublished} COUNTIES, {d.ledger.adultsNotPublishedM.toFixed(1)} M ADULTS. WE NEVER FILL A GAP.</>, tag: <HonestyChip tag="OBSERVED" detail="THE SOURCE'S OWN FLAG" /> },
    { q: "WHICH PERCENT SHOULD I USE?", a: <>CRUDE TO COUNT PEOPLE; AGE-ADJUSTED TO COMPARE PLACES. NEVER BOTH AT ONCE.<br /><span className="num-s">{hero.name.toUpperCase()}: CRUDE {hero.crude}% · AGE-ADJUSTED {hero.age_adjusted}%</span></>, tag: <HonestyChip tag="OBSERVED" /> },
    { q: "IS THE SMOOTHED NUMBER MORE TRUE?", a: <>IT IS STEADIER, NOT TRUER. IT IS DERIVED AND SHOWN BESIDE THE RAW VALUE. {d.meta.caveats.second_smoothing!.toUpperCase()}</>, tag: <HonestyChip tag="DERIVED" detail="SECOND SMOOTHING" /> },
    { q: "DOES ONE THING CAUSE THE OTHER?", a: <>{(c?.not_causal ?? "").toUpperCase()}</>, tag: <HonestyChip tag="DERIVED" detail="NOT CAUSAL" /> },
    { q: "WILL I WAIT FOR A BED?", a: <>{(cp?.no_individual_advice ?? "").toUpperCase()}</>, tag: <HonestyChip tag="SIMULATED" detail="ERLANG-C · NOT A FORECAST" /> },
    { q: "WHO STANDS BEHIND THIS?", a: <><ul className="attr">{d.meta.sources.slice(0, 4).map((s) => <li key={s.id}>{s.attribution.toUpperCase()}</li>)}</ul>NO ENDORSEMENT BY ANY SOURCE IS IMPLIED.</>, tag: <HonestyChip tag="OBSERVED" /> },
  ] : [];
  const shown = ex.slice(0, n);
  return (
    <Track id={def.id} height={def.track} landing={def.landing} className="scene scene-evidence">
      <p className="scene-kicker s07-kicker">EVIDENCE · 7 OBJECTIONS</p>
      <h2 id={`${def.id}-title`} tabIndex={-1} data-scene-heading className="serif scene-title s07-title">How we know.</h2>
      <div className="argstack" aria-live="polite">
        {shown.map((e, i) => {
          const older = shown.length - 1 - i;
          return (
            <div key={e.q} className={`ex ${older > 0 ? "ex--old" : ""}`} style={{ ["--back" as string]: older }}>
              <p className="ex__q mono-label">{e.q}</p>
              {older === 0 ? <div className="ex__a"><p>{e.a}</p><div>{e.tag}</div></div> : null}
            </div>
          );
        })}
      </div>
      <SourceFoot />
    </Track>
  );
}
