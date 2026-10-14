import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";
import { useProgress } from "../scroll/hooks";
import { windowed } from "../motion/progress";
import { HonestyChip } from "../components/HonestyChip";
import { ErrorLine, LoadingLine } from "../components/StateUI";
import { WordReveal } from "../components/WordReveal";
import { retry, useData } from "./data";
import { useMotion } from "../scroll/hooks";
import { classOf } from "./geometry";

const fmtInt = (n: number) => n.toLocaleString("en-US");

/** S00 corner labels and ledger of absence, S01 statement and cards (VISUAL_DESIGN 3.4). Portaled into the static track. */
export function AddressLayer() {
  const ds = useData();
  const motion = useMotion();
  const ledger = useRef<HTMLDivElement>(null);
  const cards = useRef<HTMLDivElement>(null);
  const compact = useRef<HTMLParagraphElement>(null);
  const chip = useRef<HTMLDivElement>(null);
  const statement = useRef<HTMLDivElement>(null);
  const head = useRef<HTMLElement | null>(null);
  useEffect(() => { head.current = document.querySelector<HTMLElement>("h1[data-hero]"); }, []);
  useProgress("address", (p) => {
    const m = motion ? 1 : 0;
    const a = windowed(p, 0, 0.4);
    if (head.current) {
      const cls = classOf(document.documentElement.clientWidth);
      const s = 1 - (cls === "D" ? 0.54 : cls === "T" ? 0.45 : 0.36) * a * m;
      head.current.style.transform = `translate(0, ${-a * (cls === "M" ? 6 : cls === "T" ? 14 : 28) * m}px) scale(${s})`;
    }
    if (ledger.current) ledger.current.style.opacity = String(1 - windowed(p, 0, 0.3) * m);
    if (compact.current) compact.current.style.opacity = String(motion ? windowed(p, 0.15, 0.4) : 0);
    if (chip.current) chip.current.style.opacity = String(motion ? 1 - windowed(p, 0.2, 0.45) : 1);
    if (statement.current) statement.current.style.opacity = String(motion ? windowed(p, 0.3, 0.4) : 1);
    if (cards.current) {
      const c = windowed(p, 0.6, 1);
      cards.current.style.opacity = String(motion ? c : 1);
      cards.current.style.transform = `translateY(${motion ? (1 - c) * 24 : 0}px)`;
      cards.current.style.pointerEvents = c > 0.2 || !motion ? "auto" : "none";
    }
  });
  const portal = document.getElementById("address-portal");
  if (!portal) return null;
  const d = ds.status === "ready" ? ds.data : null;
  const L = d?.ledger;
  const adultsM = d ? d.facts.facts.adults_total!.value / 1e6 : 0;
  return createPortal(
    <>
      <div className="intro-corner" data-intro-corner>
        {d ? (
          <>
            <p className="intro-corner__a"><span className="intro-corner__long">{d.measure.label.toUpperCase()} · CRUDE · {d.lensFile.year} BRFSS · PLACES 2025</span><span className="intro-corner__short">{d.measure.short_label.toUpperCase()} · CRUDE · {d.lensFile.year}</span></p>
            <p className="intro-corner__b">AREA = ADULTS · BRIGHTER = MORE ADULTS REPORT IT</p>
          </>
        ) : null}
      </div>
      <div className="s00-chip" ref={chip}><HonestyChip tag="OBSERVED" detail="MODEL-BASED ESTIMATE · CDC PLACES" /></div>
      {ds.status === "loading" ? <div className="s00-state"><LoadingLine file={ds.file} loaded={0} total={null} /></div> : null}
      {ds.status === "error" ? <div className="s00-state"><ErrorLine file={ds.file} reason={ds.reason} attempt={1} onRetry={retry} /></div> : null}
      {L && d ? (
        <div className="ledger" ref={ledger} aria-label="Ledger of absence">
          <p className="ledger__row"><i className="glyph glyph--lit" />{fmtInt(L.published)} COUNTIES ESTIMATED</p>
          <p className="ledger__row"><i className="glyph glyph--not" />{L.notPublished} NOT IN THIS RELEASE: {L.states.join(", ")} · {L.adultsNotPublishedM.toFixed(1)} M ADULTS</p>
          <p className="ledger__row"><i className="glyph glyph--sup" />{L.suppressed} SUPPRESSED (UNDER 50 PEOPLE): {L.suppressedNames.join(", ")}</p>
          <p className="ledger__row"><i className="glyph glyph--wide" />{L.wide > 0 ? `${L.wide} WIDE INTERVAL: HATCHED, STILL SHOWN` : `NO WIDE INTERVAL ON THIS MEASURE (WIDE = OVER ${d.meta.thresholds.wide_ci_factor}X THE MEDIAN WIDTH)`}</p>
          <p className="ledger__line">{L.states.join(", ")} NOT IN THIS RELEASE · {L.suppressed} SUPPRESSED</p>
          <p className="ledger__caveat">{d.meta.caveats.places_model_based!.toUpperCase()}</p>
        </div>
      ) : null}
      {L ? <p className="s01-compact" ref={compact}>{L.states.join(", ")} NOT IN THIS RELEASE · {L.suppressed} SUPPRESSED · {L.wide} WIDE INTERVAL</p> : null}
      <div className="s01-statement" ref={statement}>
        <WordReveal text="One question, asked of every county." as="h2" className="serif s01-title" mode={{ kind: "scrub", track: "address", from: 0.35, to: 0.75 }} />
      </div>
      {d ? (
        <div className="s01-cards" ref={cards}>
          <div className="note note--dark">
            <div className="note__top"><p className="note__head mono-label">FROM: CDC PLACES / 2025 RELEASE</p><HonestyChip tag="OBSERVED" className="note__tag" /></div>
            <p className="note__body">{d.nMeasures} MEASURES FOR {fmtInt(d.counties.n)} COUNTIES. MODEL-BASED ESTIMATES FROM A NATIONAL SURVEY, NOT COUNTS OF PATIENTS.</p>
          </div>
          <div className="note note--violet">
            <div className="note__top"><p className="note__head mono-label">FROM: THE CENSUS BUREAU / VINTAGE 2025</p><HonestyChip tag="OBSERVED" className="note__tag" /></div>
            <p className="note__body">{adultsM.toFixed(1)} M ADULTS, ONE CELL PER COUNTY. THE DISC&apos;S AREA IS THEM.</p>
          </div>
        </div>
      ) : null}
    </>,
    portal,
  );
}
