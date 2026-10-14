import { useEffect, useMemo, useState } from "react";
import { Track } from "../scroll/Track";
import { HonestyChip } from "../components/HonestyChip";
import { Radio } from "../components/Radio";
import { WordReveal } from "../components/WordReveal";
import { ArtifactStatus } from "../components/StateUI";
import { useArtifact } from "../data/useArtifact";
import { CAPACITY, WEEK } from "../app/artifacts";
import { getActive } from "../scroll/engine";
import { setView, DEFAULT_VIEW } from "../app/view";
import { useData } from "../app/data";
import { queue } from "../model/erlang";
import { rampCss, VIOLET } from "../graphics/palette";
import { wardNumbers } from "../app/TissueLayer";
import type { SceneDef } from "../app/scenes";
import { Column, Lower, SourceFoot, useSteps } from "./common";
import { classOf } from "../app/geometry";

const fmt = (n: number) => n.toLocaleString("en-US");

function Slider({ label, value, min, max, step, onChange, show }: { label: string; value: number; min: number; max: number; step: number; onChange: (v: number) => void; show: string }) {
  return (
    <label className="slider"><span className="mono-label">{label} {show}</span>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} aria-label={label} /></label>
  );
}

/** S06 Consequences: beds per 1,000, the NHSN week strip, the Ward (SIMULATED) and the queue. */
export function S06Beds({ def }: { def: SceneDef }) {
  const ds = useData();
  const d = ds.status === "ready" ? ds.data : null;
  const [cap, retryCap] = useArtifact(CAPACITY);
  const [week, retryWeek] = useArtifact(WEEK);
  const [step, setStep] = useState(0);
  const [st, setSt] = useState<string | null>(null);
  type Ward = { c: number; occupancy: number; surge: number; los: number };
  const [ov, setOv] = useState<Ward | null>(null);
  const capData = cap.status === "ready" ? cap.data : null;
  const dflt: Ward = capData ? { c: capData.defaults.c, occupancy: capData.defaults.occupancy, surge: capData.defaults.surge, los: capData.defaults.los_days } : { c: 93, occupancy: 0.75, surge: 1.0, los: 5.0 };
  const ward = ov ?? dflt;
  const touched = ov !== null;
  const setWard = (w: Ward) => setOv(w);
  const setTouched = (t: boolean) => { if (!t) setOv(null); };
  const wk = week.status === "ready" ? week.data : null;
  const state = st ?? wk?.default_state ?? "TX";
  // scene-entry self check (DR-7): the browser Erlang-C must reproduce a closed-form case, else the ward is withheld
  const selfOk = useMemo(() => { const q = queue({ c: 1, lambda_per_day: 0.025, los_days: 4 }); return Math.abs((q.p_wait ?? 0) - 0.1) < 1e-12 && Math.abs(q.p_block - 1 / 11) < 1e-12; }, []);
  useSteps(def.id, [0.08, 0.32, 0.55, 0.8], (s) => {
    setStep(s);
    if (s === 0) setView({ ...DEFAULT_VIEW });
    else if (s <= 2) setView({ ...DEFAULT_VIEW, surface: "beds" });
    else setView({ ...DEFAULT_VIEW, alpha: 0.12, ward: selfOk ? { ...ward, surge: s === 4 && !touched ? 1.25 : ward.surge } : null });
  });
  useEffect(() => { if (getActive() === def.id && step >= 3 && selfOk) setView({ ward: { ...ward, surge: step === 4 && !touched ? 1.25 : ward.surge } }); }, [ward, step, touched, selfOk, def.id]);
  const w = step >= 3 ? wardNumbers({ ...ward, surge: step === 4 && !touched ? 1.25 : ward.surge }) : null;
  const surgeShown = step === 4 && !touched ? 1.25 : ward.surge;
  const mobile = typeof document !== "undefined" && classOf(document.documentElement.clientWidth) === "M";
  const idx = wk ? wk.abbr.indexOf(state) : -1;
  const occ = wk && idx >= 0 ? wk.pct_occupied_tenths[idx]! : [];
  const gapAfter = new Set((wk?.breaks ?? []).filter((b) => b.in_window && b.week_index !== null).map((b) => b.week_index! as number));
  const stateName = (a: string) => (d ? a : a);
  void stateName;
  const lad = d && step <= 2 ? (
    <p className="ledger-line mono-label">{fmt(d.facts.facts.pos_beds_in_scope!.value)} BEDS IN {fmt(d.facts.facts.pos_hospitals_in_scope!.value)} HOSPITALS · {fmt(d.facts.facts.counties_beds_total_zero!.value)} COUNTIES WITH NONE · TOTAL BEDS, NOT STAFFED BEDS</p>
  ) : null;
  const preset = capData?.presets.find((p) => p.c === ward.c)?.id ?? "p50";
  return (
    <Track id={def.id} height={def.track} landing={def.landing} className="scene scene-beds">
      <Column>
        <p className="scene-kicker">{step >= 3 ? "ONE HOSPITAL OF " + ward.c + " BEDS · SIMULATED" : "BEDS PER 1,000 ADULTS · OBSERVED · CERTIFIED BEDS"}</p>
        <WordReveal text={step >= 3 ? "The last beds fill slowly, then all at once." : "Beds have an address too."} as="h2" className="serif scene-title" mode={{ kind: "value", t: 1 }} id={`${def.id}-title`} tabIndex={-1} data-scene-heading />
        <Lower>
        {lad}
        {step === 1 || step === 2 ? <p className="mono-label note-line">BRIGHTER = MORE BEDS PER 1,000 ADULTS · BLANK = NO ACTIVE HOSPITAL IN THE COUNTY · HATCHED = CONNECTICUT, NOT ASSIGNABLE TO A COUNTY</p> : null}
        {step >= 2 && step < 3 ? (
          <ArtifactStatus file="week_strip.json" state={week} retry={retryWeek} empty="UNAVAILABLE">{(wkd) => (
            <div className="weekstrip">
              <label className="seg-ctl seg-ctl--select"><span className="seg-ctl__label">STATE</span>
                <select value={state} onChange={(e) => setSt(e.target.value)}>{wkd.abbr.filter((a) => a !== "USA").map((a) => <option key={a} value={a}>{a}</option>)}</select></label>
              <div className="weekstrip__row" role="img" aria-label={`Weekly share of inpatient beds occupied in ${state}, ${occ.length} weeks`}>
                {occ.map((v, i) => (
                  <i key={i} className={gapAfter.has(i) ? "gap" : ""} style={{ background: v === null ? "transparent" : rampCss(VIOLET, Math.min(1, Math.max(0, (v / 10 - 40) / 60))), outline: v === null ? "1px dashed rgba(255,255,255,0.4)" : undefined }} title={`${wkd.weeks[i]}: ${v === null ? "NOT REPORTED" : (v / 10).toFixed(1) + "%"}`} />
                ))}
              </div>
              <p className="mono-label">{wkd.breaks.filter((b) => b.in_window).map((b) => b.label).join(" · ")} · STATE LEVEL ONLY: NHSN DOES NOT PUBLISH COUNTIES</p>
            </div>
          )}</ArtifactStatus>
        ) : null}
        {step >= 3 && w && capData ? (
          <div className="ward-ui">
            <Radio<string> label="HOSPITAL SIZE" value={preset} options={capData.presets.map((p) => p.id)} render={(id) => `${capData.presets.find((p) => p.id === id)!.c} BEDS`}
              onChange={(id) => { setWard({ ...ward, c: capData.presets.find((p) => p.id === id)!.c }); }} asSelect={mobile} />
            <Slider label="OCCUPANCY" value={ward.occupancy} min={capData.controls.occupancy.min} max={capData.controls.occupancy.max} step={capData.controls.occupancy.step} show={`${Math.round(ward.occupancy * 100)}%`} onChange={(v) => { setWard({ ...ward, occupancy: v }); }} />
            <Slider label="SURGE" value={surgeShown} min={capData.controls.surge.min} max={capData.controls.surge.max} step={capData.controls.surge.step} show={`x${surgeShown.toFixed(2)}`} onChange={(v) => { setWard({ ...ward, surge: v }); }} />
            <Slider label="LENGTH OF STAY" value={ward.los} min={capData.controls.los_days.min} max={capData.controls.los_days.max} step={capData.controls.los_days.step} show={`${ward.los} DAYS`} onChange={(v) => { setWard({ ...ward, los: v }); }} />
            <p className="ward-read mono-label" aria-live="polite">
              OFFERED LOAD {w.q.offered_load.toFixed(1)} ERLANGS · ρ {w.q.rho.toFixed(2)} ·{" "}
              {w.q.stable ? <>P(WAIT) {(w.q.p_wait! * 100).toFixed(1)}% · MEAN WAIT {(w.q.wq_days! / ward.los).toFixed(2)} X LENGTH OF STAY</> : <span className="warn">UNSTABLE QUEUE: ρ ≥ 1, THE WAIT GROWS WITHOUT LIMIT</span>}
              {w.queueMore > 0 ? ` · +${w.queueMore} MORE WAITING` : ""}
            </p>
            <button type="button" className="btn-square" onClick={() => setTouched(false)}>RESET</button>
            <p className="caveat mono-label">{capData.no_individual_advice.toUpperCase()}</p>
            <p className="caveat mono-label">{capData.scale_note.toUpperCase()}</p>
            <HonestyChip tag="SIMULATED" detail="ERLANG-C · NOT A FORECAST" />
          </div>
        ) : null}
        {step >= 3 && !capData ? <ArtifactStatus file="capacity_model.json" state={cap} retry={retryCap} empty="UNAVAILABLE">{() => null}</ArtifactStatus> : null}
        {step >= 3 && !selfOk ? <p className="state-line">THE QUEUE SELF-CHECK FAILED: THE WARD IS WITHHELD</p> : null}
        {step < 3 ? <HonestyChip tag="OBSERVED" detail="CERTIFIED BEDS, NOT STAFFED BEDS" /> : null}
        <SourceFoot />
        </Lower>
      </Column>
    </Track>
  );
}
