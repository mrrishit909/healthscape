import { StoryDeck, type DeckCard } from "../components/StoryDeck";
import { Track } from "../scroll/Track";
import { HonestyChip } from "../components/HonestyChip";
import { ArtifactStatus } from "../components/StateUI";
import { useArtifact } from "../data/useArtifact";
import { RECON } from "../app/artifacts";
import { useData } from "../app/data";
import { setView, DEFAULT_VIEW } from "../app/view";
import { useSteps } from "./common";
import type { SceneDef } from "../app/scenes";

const fmt = (n: number) => n.toLocaleString("en-US");

function IntervalBar({ low, high, value, scale = 50 }: { low: number; high: number; value: number; scale?: number }) {
  const pct = (v: number) => `${(v / scale) * 100}%`;
  return (
    <div className="ibar" role="img" aria-label={`Estimate ${value} percent, 95 percent interval ${low} to ${high}`}>
      <i className="ibar__range" style={{ left: pct(low), width: `calc(${pct(high)} - ${pct(low)})` }} />
      <i className="ibar__val" style={{ left: pct(value) }} />
      <span className="ibar__t mono-label">{low}-{high}% (95%)</span>
    </div>
  );
}

/** S02 Origin of the Data: four story cards (VISUAL_DESIGN S02). */
export function S02Estimates({ def }: { def: SceneDef }) {
  const ds = useData();
  const [rec, retry] = useArtifact(RECON);
  useSteps(def.id, [], () => setView({ ...DEFAULT_VIEW, selected: null }));
  const d = ds.status === "ready" ? ds.data : null;
  const hero = d?.facts.records.hero_county?.value as { name: string; state: string; crude: number; crude_low: number; crude_high: number; age_adjusted: number } | undefined;
  const lonely = d?.measures.find((m) => m.id === "LONELINESS");
  const cards: DeckCard[] = d && hero ? [
    {
      variant: "dark", chip: "ESTIMATE", title: "An estimate, not a count.",
      body: <>{d.meta.caveats.places_model_based!.toUpperCase()} {d.meta.caveats.places_no_evaluation!.toUpperCase()}</>,
      visual: <div className="deck-vis"><p className="mono-label">BRFSS {d.lensFile.year} SURVEY → SMALL-AREA MODEL → COUNTY ESTIMATE ± 95%</p><IntervalBar low={hero.crude_low} high={hero.crude_high} value={hero.crude} /><p className="mono-label">{hero.name.toUpperCase()} COUNTY, {hero.state} · {d.measure.short_label.toUpperCase()} · CRUDE</p></div>,
      tag: <HonestyChip tag="OBSERVED" detail="MODEL-BASED ESTIMATE" />,
    },
    {
      variant: "violet", chip: "TWO PERCENTS", title: "Two kinds of percent.",
      body: <>CRUDE COUNTS THIS COUNTY&apos;S ADULTS. AGE-ADJUSTED COMPARES COUNTIES AS IF THEY WERE THE SAME AGE. THEY ARE NEVER MIXED HERE.</>,
      visual: <div className="deck-vis deck-vis--two"><div><p className="num">{hero.crude}%</p><p className="mono-label">CRUDE · SHARE OF THIS COUNTY&apos;S ADULTS</p></div><div><p className="num">{hero.age_adjusted}%</p><p className="mono-label">AGE-ADJUSTED · AS IF IT HAD THE STANDARD AGE MIX</p></div></div>,
      tag: <HonestyChip tag="OBSERVED" detail={`${hero.name.toUpperCase()}, ${hero.state}`} />,
    },
    {
      variant: "dark", chip: "ABSENCE", title: "What is missing stays missing.",
      body: <>NOT IN THIS RELEASE, SUPPRESSED, OR UNCERTAIN: EACH LOOKS DIFFERENT, AND NONE IS EVER FILLED IN.</>,
      visual: <div className="deck-vis">
        <p className="mono-label"><i className="glyph glyph--not" /> NOT IN THIS RELEASE · {d.ledger.notPublished} COUNTIES · {d.ledger.states.join(", ")}</p>
        <p className="mono-label"><i className="glyph glyph--sup" /> SUPPRESSED (UNDER 50 PEOPLE) · {d.ledger.suppressed} · {d.ledger.suppressedNames.join(", ")}</p>
        <p className="mono-label"><i className="glyph glyph--wide" /> WIDE INTERVAL · {d.ledger.wide} ON THIS MEASURE</p>
        {lonely ? <p className="mono-label">SOCIAL-NEEDS MEASURES: {lonely.n_not_published.crude} COUNTIES IN {lonely.states_not_published.length} STATES NOT IN THIS RELEASE ({((d.facts.facts.adults_social_needs_not_published!.value / d.facts.facts.adults_total!.value) * 100).toFixed(1)}% OF ADULTS)</p> : null}
      </div>,
      tag: <HonestyChip tag="OBSERVED" />,
    },
    {
      variant: "dark", chip: "SOURCES", title: "Four sources, one ledger.",
      body: <>EVERY JOIN AND EVERY DROP IS COUNTED.</>,
      visual: <div className="deck-vis">
        <ArtifactStatus file="reconciliation.json" state={rec} retry={retry} empty="UNAVAILABLE">{(r) => (
          <>
            <p className="mono-label">JOIN · {fmt(r.join_ledger.places_locations)} PLACES LOCATIONS → {fmt(r.join_ledger.places_county_locations)} COUNTIES → {fmt(r.join_ledger.matched_places_pep)} MATCHED TO PEP → {fmt(r.join_ledger.matched_places_boundary)} TO BOUNDARIES</p>
            <p className="mono-label">BEDS · {fmt(r.pos_bed_ledger.in_scope_beds)} IN {fmt(r.pos_bed_ledger.in_scope_hospitals)} HOSPITALS · {fmt(r.pos_bed_ledger.assigned_to_county_beds)} ASSIGNED TO A COUNTY · {fmt(r.pos_bed_ledger.unassigned_beds)} NOT ASSIGNABLE</p>
          </>
        )}</ArtifactStatus>
        <ul className="attr">{d.meta.sources.slice(0, 4).map((s) => <li key={s.id} className="mono-label">{s.attribution.toUpperCase()}</li>)}</ul>
        <p className="attr-short mono-label">SOURCES: {d.meta.sources.slice(0, 4).map((s) => s.name.split(/[,(]/)[0]!.toUpperCase()).join(" · ")}</p>
      </div>,
      tag: <HonestyChip tag="OBSERVED" detail="DERIVED LEDGER" />,
    },
  ] : [];
  return (
    <Track id={def.id} height={def.track} landing={def.landing} className="scene scene-estimates">
      <p className="scene-kicker s02-kicker">WHAT THE NUMBERS ARE · AND WHAT THEY ARE NOT</p>
      {cards.length ? <StoryDeck track={def.id} cards={cards} /> : <p className="state-line s02-wait">{ds.status === "error" ? "UNAVAILABLE" : "LOADING ESTIMATES"}</p>}
    </Track>
  );
}
