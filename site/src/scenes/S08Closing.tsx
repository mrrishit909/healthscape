import { useEffect, useRef } from "react";
import { Track } from "../scroll/Track";
import { WordReveal } from "../components/WordReveal";
import { getActive, jumpTo } from "../scroll/engine";
import { useProgress } from "../scroll/hooks";
import { setView, view } from "../app/view";
import { motionEnabled } from "../state/motion";
import { LINKS, type SceneDef } from "../app/scenes";
import { useData } from "../app/data";

/** S08 Conclusion: the disc returns to G0 on the visitor's last lens, then divides again (the echo). */
export function S08Closing({ def, onReplay }: { def: SceneDef; onReplay: () => void }) {
  const ds = useData();
  const d = ds.status === "ready" ? ds.data : null;
  const armed = useRef(true);
  useProgress(def.id, (p) => {
    if (getActive() !== def.id) return;
    // keep the visitor's lens; clear scene-specific state
    if (view.get().ward || view.get().surface !== "tissue" || view.get().selected !== null || view.get().alpha !== 1) setView({ ward: null, surface: "tissue", selected: null, alpha: 1 });
    if (p >= 0.7 && armed.current) {
      armed.current = false;
      if (motionEnabled()) setView({ echoStart: performance.now() });
    }
    if (p < 0.68) armed.current = true;
  });
  useEffect(() => () => { armed.current = true; }, []);
  return (
    <Track id={def.id} height={def.track} landing={def.landing} className="scene scene-closing">
      <div className="s08-scrim" aria-hidden="true" />
      <WordReveal as="h2" id={`${def.id}-title`} tabIndex={-1} data-scene-heading className="serif s08-para" mode={{ kind: "scrub", track: def.id, from: 0.35, to: 0.65 }}
        text="Three thousand places, one question, and a different answer at every address. Some answers are uncertain, some are missing, and none is a diagnosis. Health has an address; this is what the published numbers can say about each one." />
      <ul className="s08-links">
        <li><button type="button" className="text-btn" onClick={() => jumpTo("slide", undefined, { push: true, focus: true })}>→ OPEN THE SLIDE</button></li>
        <li><button type="button" className="text-btn" onClick={onReplay}>→ REPLAY THE INTRO</button></li>
        <li><a className="text-btn" href={`${LINKS.source}/blob/main/docs/METHODOLOGY.md`}>→ METHODOLOGY</a></li>
        <li><a className="text-btn" href={LINKS.source}>→ SOURCE CODE</a></li>
      </ul>
      <footer className="s08-foot mono-label">
        {d ? d.meta.sources.slice(0, 4).map((s) => <span key={s.id}>{s.attribution.toUpperCase()}. </span>) : null}
        <span>{d?.meta.caveats.places_model_based?.toUpperCase()} {d?.meta.caveats.places_no_evaluation?.toUpperCase()} NOT MEDICAL ADVICE. NO ENDORSEMENT BY ANY SOURCE IS IMPLIED.</span>
      </footer>
    </Track>
  );
}
