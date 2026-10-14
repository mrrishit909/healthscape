import { useEffect, useMemo, useRef, useState } from "react";
import { Track } from "../scroll/Track";
import { HonestyChip } from "../components/HonestyChip";
import { Radio } from "../components/Radio";
import { setView, DEFAULT_VIEW, typeAllowed, withWeight, type DType } from "../app/view";
import { getActive } from "../scroll/engine";
import { useActiveScene } from "../scroll/hooks";
import { view } from "../app/view";
import type { SceneDef } from "../app/scenes";
import { Caption, Legend, SourceFoot, TYPE_NAME, useSteps } from "./common";
import { useMeasureView } from "./useMeasure";
import { ledgerCounts } from "../graphics/cells";
import { drawWard } from "../graphics/ward";
import { wardNumbers } from "../app/TissueLayer";
import { useArtifact } from "../data/useArtifact";
import { CAPACITY } from "../app/artifacts";
import { classOf } from "../app/geometry";
import { ErrorLine } from "../components/StateUI";

const fmt = (n: number) => n.toLocaleString("en-US");

function WardMini({ c, lit, added, queue }: { c: number; lit: number; added: number; queue: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const cv = ref.current!, ctx = cv.getContext("2d")!;
    ctx.clearRect(0, 0, cv.width, cv.height);
    drawWard(ctx, { cx: 70, cy: 70, R: 62, c, lit, added, queue, queueMore: 0, alpha: 1 }, null);
  }, [c, lit, added, queue]);
  return <canvas ref={ref} width={320} height={140} className="ward-mini" aria-hidden="true" />;
}

/** THE SLIDE: free exploration. One store; disc, caption, legend, ledger, inspector and the URL derive from it. */
export function Slide({ def }: { def: SceneDef }) {
  const { v, d, m, pair } = useMeasureView();
  const [search, setSearch] = useState("");
  const [find, setFind] = useState("");
  const [cap, retryCap] = useArtifact(CAPACITY, false);
  const [, setQueueOpen] = useState(false);
  const [ward, setWard] = useState({ c: 93, occupancy: 0.75, surge: 1.0, los: 5.0 });
  useSteps(def.id, [], () => { /* the visitor owns the view here */ });
  const active = useActiveScene();
  const wasActive = useRef(false);
  useEffect(() => {
    if (active === def.id && !wasActive.current) setView({ ward: null, surface: "tissue", alpha: 1, selected: null, echoStart: 0, dim: view.get().dim.kind === "state" ? view.get().dim : { kind: "none" } });
    wasActive.current = active === def.id;
  }, [active, def.id]);
  // URL: query string derived from the store (never the hash, which the scene router owns)
  useEffect(() => {
    if (getActive() !== def.id) return;
    const q = new URLSearchParams({ m: v.measure, t: v.type, w: v.weight, v: v.values });
    if (v.dim.kind === "state") q.set("s", v.dim.abbr);
    history.replaceState(history.state, "", `${location.pathname}?${q.toString()}${location.hash}`);
  }, [v.measure, v.type, v.weight, v.values, v.dim, def.id]);
  useEffect(() => {
    const q = new URLSearchParams(location.search);
    const mm = q.get("m");
    if (!mm) return;
    const t = q.get("t") === "age_adjusted" ? "age_adjusted" : "crude", w = q.get("w") === "PLACES" ? "PLACES" : "PEOPLE";
    setView({ measure: mm, type: typeAllowed(w, t) ? t : "crude", weight: w, values: q.get("v") === "smoothed" ? "smoothed" : "raw", dim: q.get("s") ? { kind: "state", abbr: q.get("s")! } : { kind: "none" } });
  }, []);
  const groups = useMemo(() => {
    const g = new Map<string, { id: string; label: string }[]>();
    for (const x of d?.measures ?? []) {
      if (search && !x.label.toLowerCase().includes(search.toLowerCase())) continue;
      if (!g.has(x.category)) g.set(x.category, []);
      g.get(x.category)!.push({ id: x.id, label: x.short_label });
    }
    return [...g.entries()];
  }, [d, search]);
  const states = useMemo(() => [...new Set(d?.counties.state ?? [])].sort(), [d]);
  const L = pair ? ledgerCounts(pair[v.type]) : null;
  const mobile = typeof document !== "undefined" && classOf(document.documentElement.clientWidth) === "M";
  const stateCount = d && v.dim.kind === "state" && pair ? (() => { let n = 0; for (let i = 0; i < d.counties.n; i++) if (d.counties.state[i] === v.dim.abbr && pair[v.type].status[i] === 0) n++; return n; })() : null;
  const doFind = (text: string) => {
    setFind(text);
    if (!d) return;
    const k = text.toUpperCase();
    for (let i = 0; i < d.counties.n; i++) if (`${d.counties.name[i]!.toUpperCase()}, ${d.counties.state[i]}` === k) { setView({ selected: i }); return; }
  };
  const w = wardNumbers(ward);
  const smoothed = v.values === "smoothed";
  return (
    <Track id={def.id} height="auto" landing={0} className="scene scene-slide">
      <div className="slide-wrap">
        <div className="slide-head">
          <p className="scene-kicker">THE SLIDE</p>
          <h2 id={`${def.id}-title`} tabIndex={-1} data-scene-heading className="serif scene-title">Put any measure under the light.</h2>
          <p className="mono-label">ESTIMATES FOR PLACES, NOT PEOPLE. NOTHING HERE IS MEDICAL ADVICE.</p>
        </div>
        <div className="slide-side">
        <div className="slide-rail" role="group" aria-label="Controls">
          <label className="seg-ctl seg-ctl--select"><span className="seg-ctl__label">FIND</span>
            <input type="search" placeholder="SEARCH MEASURES" value={search} onChange={(e) => setSearch(e.target.value)} aria-label="Search measures" className="rail-input" /></label>
          <label className="seg-ctl seg-ctl--select"><span className="seg-ctl__label">MEASURE</span>
            <select value={v.measure} onChange={(e) => setView({ measure: e.target.value })}>
              {groups.map(([cat, items]) => <optgroup key={cat} label={cat.toUpperCase()}>{items.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}</optgroup>)}
            </select></label>
          <Radio<DType> label="TYPE" value={v.type} options={["crude", "age_adjusted"] as const} render={(t) => TYPE_NAME[t]} disabled={(t) => (typeAllowed(v.weight, t) ? null : "COUNTS OF PEOPLE USE CRUDE PREVALENCE ONLY")} onChange={(t) => setView({ type: t })} asSelect={mobile} />
          <Radio<"PEOPLE" | "PLACES"> label="WEIGHT" value={v.weight} options={["PEOPLE", "PLACES"] as const} onChange={(x) => setView(withWeight(v, x))} asSelect={mobile} />
          <Radio<"raw" | "smoothed"> label="VALUES" value={v.values} options={["raw", "smoothed"] as const} render={(x) => (x === "raw" ? "RAW" : "SMOOTHED")} onChange={(x) => setView({ values: x })} asSelect={mobile} />
          <label className="seg-ctl seg-ctl--select"><span className="seg-ctl__label">STATE</span>
            <select value={v.dim.kind === "state" ? v.dim.abbr : ""} onChange={(e) => setView({ dim: e.target.value ? { kind: "state", abbr: e.target.value } : { kind: "none" } })}>
              <option value="">ALL STATES</option>{states.map((s) => <option key={s} value={s}>{s}</option>)}</select></label>
          <label className="seg-ctl seg-ctl--select"><span className="seg-ctl__label">COUNTY</span>
            <input list="county-list" className="rail-input" placeholder="FIND A COUNTY" value={find} onChange={(e) => doFind(e.target.value)} aria-label="Find a county" />
            <datalist id="county-list">{d ? d.counties.name.map((n, i) => <option key={d.counties.fips[i]} value={`${n.toUpperCase()}, ${d.counties.state[i]}`} />) : null}</datalist></label>
          <button type="button" className="btn-square" onClick={() => { setFind(""); setSearch(""); setView({ ...DEFAULT_VIEW }); }}>RESET</button>
        </div>
        <div className="slide-read">
          {m ? <Caption m={m} type={v.type} weight={v.weight} smoothed={smoothed} /> : null}
          {pair ? <Legend knots={pair.knots[v.type]} smoothed={smoothed} /> : null}
          {L && d && m ? (
            <p className="ledger-line mono-label" aria-live="polite">
              {fmt(L.published)} OF {fmt(d.counties.n)} COUNTIES PUBLISHED · {fmt(L.notPublished)} NOT IN THIS RELEASE{m.states_not_published.length ? ` (${m.states_not_published.join(", ")})` : ""} · {L.suppressed} SUPPRESSED · {L.wide} WIDE INTERVAL
              {stateCount !== null ? ` · ${v.dim.kind === "state" ? v.dim.abbr : ""}: ${stateCount === 0 ? "NO PUBLISHED ESTIMATES FOR THIS STATE IN THIS MEASURE" : `${stateCount} COUNTIES PUBLISHED`}` : ""}
            </p>
          ) : null}
          {smoothed && d ? <p className="caveat mono-label">{d.meta.caveats.second_smoothing!.toUpperCase()}</p> : null}
          <HonestyChip tag={smoothed ? "DERIVED" : "OBSERVED"} detail={smoothed ? "EB-SMOOTHED · SECOND SMOOTHING" : `MODEL-BASED ESTIMATE · ${TYPE_NAME[v.type]}`} />
          <p className="mono-label note-line">CLICK OR TAP ANY CELL TO OPEN THE COUNTY INSPECTOR.</p>
        </div>
        <details className="queue-calc" onToggle={(e) => { const o = (e.currentTarget as HTMLDetailsElement).open; setQueueOpen(o); if (o) retryCap(); }}>
          <summary className="text-btn">QUEUE CALCULATOR · SIMULATED</summary>
          {cap.status === "error" ? <ErrorLine file="capacity_model.json" reason={cap.reason} attempt={cap.attempt} onRetry={retryCap} /> : null}
          <div className="queue-body">
            <WardMini c={ward.c} lit={w.lit} added={w.added} queue={w.queueCells} />
            <label className="slider"><span className="mono-label">BEDS {ward.c}</span><input type="range" min={10} max={500} step={1} value={ward.c} onChange={(e) => setWard({ ...ward, c: Number(e.target.value) })} aria-label="Beds" /></label>
            <label className="slider"><span className="mono-label">OCCUPANCY {Math.round(ward.occupancy * 100)}%</span><input type="range" min={0.3} max={0.99} step={0.01} value={ward.occupancy} onChange={(e) => setWard({ ...ward, occupancy: Number(e.target.value) })} aria-label="Occupancy" /></label>
            <label className="slider"><span className="mono-label">SURGE x{ward.surge.toFixed(2)}</span><input type="range" min={0.5} max={1.5} step={0.05} value={ward.surge} onChange={(e) => setWard({ ...ward, surge: Number(e.target.value) })} aria-label="Surge" /></label>
            <p className="ward-read mono-label" aria-live="polite">ρ {w.q.rho.toFixed(2)} · {w.q.stable ? `P(WAIT) ${(w.q.p_wait! * 100).toFixed(1)}% · MEAN WAIT ${(w.q.wq_days! / ward.los).toFixed(2)} X LENGTH OF STAY` : "UNSTABLE QUEUE: ρ ≥ 1, THE WAIT GROWS WITHOUT LIMIT"}</p>
            <p className="caveat mono-label">{(cap.status === "ready" ? cap.data.no_individual_advice : "THIS SCENARIO IS ABOUT SYSTEMS, NOT PEOPLE.").toUpperCase()}</p>
          </div>
        </details>
        <SourceFoot />
        </div>
      </div>
    </Track>
  );
}
