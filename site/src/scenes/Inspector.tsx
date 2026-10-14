import { useSyncExternalStore } from "react";
import { createPortal } from "react-dom";
import { Sheet } from "../components/Sheet";
import { HonestyChip } from "../components/HonestyChip";
import { ArtifactStatus } from "../components/StateUI";
import { useArtifact } from "../data/useArtifact";
import { estimateSpec, type Estimate } from "../app/artifacts";
import { view, setView } from "../app/view";
import { useData } from "../app/data";
import { lensReady, useLens } from "../app/lenses";
import { classOf } from "../app/geometry";
import { TYPE_NAME } from "./common";

/** County inspector (interaction 9): raw value, interval, smoothed value and shrinkage side by side, rank, absence in words. */
export function Inspector() {
  const v = useSyncExternalStore(view.subscribe, view.get, view.get);
  const ds = useData();
  const d = ds.status === "ready" ? ds.data : null;
  const i = v.selected;
  const pair = lensReady(useLens(d && i !== null ? v.measure : null));
  const [est, retry] = useArtifact(estimateSpec(v.measure), i !== null);
  if (i === null || !d || typeof document === "undefined") return null;
  const m = d.measures.find((x) => x.id === v.measure);
  const cls = classOf(document.documentElement.clientWidth);
  const status = pair ? pair[v.type].status[i]! : 0;
  const body = (
    <div className="inspector__body">
      <p className="mono-label">{d.counties.state[i]} · {["", "VERY SMALL (50 TO 999)", "SMALL (1,000 TO 4,999)", "STABLE (5,000 OR MORE)"][d.counties.pop_class[i]!] ?? ""} · {d.counties.pop18_places[i]!.toLocaleString("en-US")} ADULTS</p>
      <h3 className="serif insp-title">{d.counties.name[i]} County</h3>
      {m ? <p className="mono-label">{m.label.toUpperCase()} · {TYPE_NAME[v.type]} · {m.year}</p> : null}
      {status === 1 ? <p className="state-line">NOT IN THIS RELEASE · THE SOURCE HAS NO 2023 ESTIMATE FOR THIS COUNTY AND NONE IS FILLED IN</p> : null}
      {status === 2 ? <p className="state-line">SUPPRESSED · UNDER 50 PEOPLE · THE SOURCE'S OWN FLAG</p> : null}
      {status === 0 ? (
        <ArtifactStatus file={`estimates/${v.measure}.json`} state={est} retry={retry} empty="UNAVAILABLE">{(e: Estimate) => {
          const t = e[v.type];
          const val = t.value[i], lo = t.low[i], hi = t.high[i], sm = t.eb.smoothed[i], sh = t.eb.shrinkage[i], rk = t.rank_pct[i];
          return (
            <>
              <p className="insp-num">{val}%</p>
              <p className="mono-label">95% INTERVAL {lo}-{hi}% · RAW, AS PUBLISHED</p>
              <p className="mono-label insp-aqua">SMOOTHED {sm}% · SHRINKAGE {sh} · DERIVED, BESIDE THE RAW VALUE</p>
              {rk !== null && rk !== undefined ? <p className="mono-label insp-aqua">RANK {Math.round(rk * 100)}TH PERCENTILE OF PUBLISHED COUNTIES · DERIVED</p> : null}
              {pair && pair[v.type].wide[i] ? <p className="mono-label">WIDE INTERVAL: HATCHED, STILL SHOWN</p> : null}
            </>
          );
        }}</ArtifactStatus>
      ) : null}
      <p className="mono-label">BEDS {d.counties.beds_status[i] === 1 ? "NOT ASSIGNABLE TO A COUNTY" : d.counties.beds_total[i] === 0 ? "· NO ACTIVE HOSPITAL" : `${d.counties.beds_total[i]!.toLocaleString("en-US")} CERTIFIED · ${d.counties.beds_per_1000[i]!.toFixed(1)} PER 1,000`}</p>
      <p className="mono-label caveat">{d.meta.caveats.ecological!.toUpperCase()}</p>
      <HonestyChip tag="OBSERVED" detail="MODEL-BASED ESTIMATE" />
      <button type="button" className="btn-square" onClick={() => setView({ selected: null })}>CLOSE</button>
    </div>
  );
  if (cls === "D") return createPortal(<aside className="inspector" aria-label="County inspector">{body}</aside>, document.body);
  return <Sheet open onClose={() => setView({ selected: null })} title="County inspector">{body}</Sheet>;
}
