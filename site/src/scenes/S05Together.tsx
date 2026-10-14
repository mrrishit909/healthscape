import { useEffect, useRef, useState } from "react";
import { Track } from "../scroll/Track";
import { HonestyChip } from "../components/HonestyChip";
import { Radio } from "../components/Radio";
import { WordReveal } from "../components/WordReveal";
import { ArtifactStatus } from "../components/StateUI";
import { useArtifact } from "../data/useArtifact";
import { CORR } from "../app/artifacts";
import { getActive } from "../scroll/engine";
import { setView, DEFAULT_VIEW, type DType } from "../app/view";
import { lensReady, useLens } from "../app/lenses";
import { useData } from "../app/data";
import { spearman } from "../model/stats";
import type { SceneDef } from "../app/scenes";
import { Column, Lower, SourceFoot, TYPE_NAME, useSteps } from "./common";
import { classOf } from "../app/geometry";

const fmt = (n: number) => n.toLocaleString("en-US");

/** S05 Experiment: measures that move together. One ramp, two levels, words (VISUAL_DESIGN S05). */
export function S05Together({ def }: { def: SceneDef }) {
  const ds = useData();
  const d = ds.status === "ready" ? ds.data : null;
  const [corr, retry] = useArtifact(CORR);
  const [type, setType] = useState<DType>("crude");
  const [custom, setCustom] = useState<{ a: string; b: string } | null>(null);
  const [step, setStep] = useState(0);
  const lastStep = useRef(0);
  const c = corr.status === "ready" ? corr.data : null;
  const pairs = c ? c.s05_pairs[type] : [];
  const sel = custom ?? (pairs.length ? { a: pairs[Math.min(pairs.length - 1, Math.max(0, step - 1))]!.a, b: pairs[Math.min(pairs.length - 1, Math.max(0, step - 1))]!.b } : null);
  const apply = (a: string, b: string, t: DType) => setView({ ...DEFAULT_VIEW, measure: a, weight: "PLACES", type: t, dim: { kind: "agree", b } });
  useSteps(def.id, [0.12, 0.45, 0.78], (s) => {
    if (s !== lastStep.current) { lastStep.current = s; setStep(s); setCustom(null); }
    const p = pairs[Math.min(pairs.length - 1, Math.max(0, s - 1))];
    const cur = custom && s === lastStep.current ? custom : p ? { a: p.a, b: p.b } : null;
    if (cur) apply(cur.a, cur.b, type);
  });
  useEffect(() => { if (sel && getActive() === def.id) apply(sel.a, sel.b, type); }, [sel?.a, sel?.b, type]); // eslint-disable-line react-hooks/exhaustive-deps
  const la = lensReady(useLens(sel?.a)), lb = lensReady(useLens(sel?.b));
  const stat = la && lb ? spearman(Float64Array.from(la[type].value, (v) => v / 10), la[type].status, Float64Array.from(lb[type].value, (v) => v / 10), lb[type].status) : null;
  const floor = c?.s05_floor_n ?? 30;
  const small = stat !== null && stat.n < floor;
  const label = (id: string) => d?.measures.find((m) => m.id === id)?.short_label ?? id;
  const ids = d?.measures.map((m) => m.id) ?? [];
  const mobile = typeof document !== "undefined" && classOf(document.documentElement.clientWidth) === "M";
  return (
    <Track id={def.id} height={def.track} landing={def.landing} className="scene scene-together">
      <Column>
        <p className="scene-kicker">AGREEMENT ACROSS COUNTIES · PLACES · {TYPE_NAME[type]}</p>
        <WordReveal text="Measures that move together." as="h2" className="serif scene-title" mode={{ kind: "scrub", track: def.id, from: 0.0, to: 0.12 }} id={`${def.id}-title`} tabIndex={-1} data-scene-heading />
        <div className="ctl-row">
          <label className="seg-ctl seg-ctl--select"><span className="seg-ctl__label">MEASURE A</span>
            <select value={sel?.a ?? ""} onChange={(e) => { const x = { a: e.target.value, b: sel?.b === e.target.value ? ids.find((i) => i !== e.target.value)! : sel?.b ?? ids[1]! }; setCustom(x); apply(x.a, x.b, type); }}>
              {ids.map((i) => <option key={i} value={i}>{label(i)}</option>)}
            </select></label>
          <label className="seg-ctl seg-ctl--select"><span className="seg-ctl__label">MEASURE B</span>
            <select value={sel?.b ?? ""} onChange={(e) => { const x = { a: sel?.a === e.target.value ? ids.find((i) => i !== e.target.value)! : sel?.a ?? ids[0]!, b: e.target.value }; setCustom(x); apply(x.a, x.b, type); }}>
              {ids.map((i) => <option key={i} value={i}>{label(i)}</option>)}
            </select></label>
          <Radio<DType> label="TYPE" value={type} options={["crude", "age_adjusted"] as const} render={(t) => TYPE_NAME[t]} onChange={(t) => { setType(t); setCustom(null); }} asSelect={mobile} />
        </div>
        <Lower>
        <ArtifactStatus file="correlations.json" state={corr} retry={retry} empty="UNAVAILABLE">{(cc) => (
          <>
            <p className="rho-line mono-label">{stat && !small ? <>SPEARMAN ρ {stat.rho.toFixed(2)} · n {fmt(stat.n)} COUNTIES · {TYPE_NAME[type]}</> : small ? <>TOO FEW COUNTIES WITH BOTH (n {stat?.n}, FLOOR {floor})</> : "COMPUTING FROM THE LENS FILES"}</p>
            <p className="legend-words mono-label">BRIGHT: BOTH ABOVE OR BOTH BELOW THE MEDIAN · DIM: ONE ABOVE, ONE BELOW · ABSENT COUNTIES STAY ABSENT</p>
            <p className="caveat mono-label">{cc.not_causal.toUpperCase()}</p>
            <p className="caveat mono-label">{cc.model_inputs_caveat.toUpperCase()}</p>
            {d ? <p className="caveat mono-label">{d.meta.caveats.ecological!.toUpperCase()}</p> : null}
          </>
        )}</ArtifactStatus>
        <HonestyChip tag="DERIVED" detail="SPEARMAN ρ · NOT CAUSAL" />
        <SourceFoot />
        </Lower>
      </Column>
    </Track>
  );
}
