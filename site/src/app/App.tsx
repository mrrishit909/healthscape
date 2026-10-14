import { useEffect, useLayoutEffect } from "react";
import { Nav } from "../components/Nav";
import { Track } from "../scroll/Track";
import { jumpTo, registerTrack, resolveInitialHash } from "../scroll/engine";
import { useActiveScene } from "../scroll/hooks";
import { NAV_ITEMS, SCENES, navActive, type SceneDef } from "./scenes";
import { useIntro } from "./useIntro";
import { load } from "./data";
import { TissueLayer } from "./TissueLayer";
import { AddressLayer } from "./AddressLayer";
import { S02Estimates } from "../scenes/S02Estimates";
import { S03aPeople, S03bPlaces } from "../scenes/S03Mechanism";
import { S04Small } from "../scenes/S04Small";
import { S05Together } from "../scenes/S05Together";
import { S06Beds } from "../scenes/S06Beds";
import { S07Evidence } from "../scenes/S07Evidence";
import { Slide } from "../scenes/Slide";
import { S08Closing } from "../scenes/S08Closing";
import { Inspector } from "../scenes/Inspector";

const SCENE_COMPONENTS: Record<string, (p: { def: SceneDef }) => React.ReactNode> = {
  estimates: S02Estimates, people: S03aPeople, places: S03bPlaces, small: S04Small, together: S05Together, beds: S06Beds, evidence: S07Evidence, slide: Slide,
};

function Placeholder({ s }: { s: SceneDef }) {
  return (
    <Track id={s.id} height={s.track} landing={s.landing} className={`scene scene-${s.id} scene--placeholder`}>
      <div className="placeholder">
        <p className="scene-kicker">{s.code} · {s.nav ?? "CLOSING"}</p>
        <h2 id={`${s.id}-title`} tabIndex={-1} data-scene-heading className="placeholder__title">{s.title}</h2>
      </div>
    </Track>
  );
}

/** App: the static address track (index.html), the Tissue canvas layer, the React scenes and the nav. */
export function App() {
  const active = useActiveScene();
  const intro = useIntro();
  useLayoutEffect(() => {
    const el = document.getElementById("address");
    return el ? registerTrack("address", el, SCENES[0]!.landing) : undefined;
  }, []);
  useEffect(() => { void load(); }, []);
  useEffect(() => { resolveInitialHash(); }, []);
  return (
    <>
      <TissueLayer />
      <AddressLayer />
      <Nav
        items={NAV_ITEMS}
        active={navActive(active)}
        onJump={(id) => jumpTo(id, undefined, { push: true, focus: true })}
        introPlaying={!intro.navIn}
        onSkip={intro.skip}
        onReplay={intro.replay}
      />
      {SCENES.slice(1).map((s) => {
        if (s.id === "closing") return <S08Closing key={s.id} def={s} onReplay={intro.replay} />;
        const C = SCENE_COMPONENTS[s.id];
        return C ? <C key={s.id} def={s} /> : <Placeholder key={s.id} s={s} />;
      })}
      <Inspector />
    </>
  );
}
