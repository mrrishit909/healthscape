import { useEffect, useRef, type ReactNode } from "react";
import { getActive, getProgress } from "../scroll/engine";
import { useActiveScene, useLatest, useProgress } from "../scroll/hooks";
import { stepState } from "../motion/progress";
import { VIOLET, AQUA } from "../graphics/palette";
import type { MeasureInfo } from "../app/data";
import type { DType } from "../app/view";
import type { Weighting } from "../model/layout";

/** Steps with hysteresis for a pinned scene; `apply` runs on every progress tick of the ACTIVE scene (setView is idempotent). */
export function useSteps(id: string, thresholds: readonly number[], apply: (step: number, p: number) => void) {
  const prev = useRef(0);
  const cb = useLatest(apply);
  useProgress(id, (p) => {
    if (getActive() !== id) return;
    prev.current = stepState(prev.current, p, thresholds);
    cb.current(prev.current, p);
  });
  // a direct jump changes the active scene after the progress tick: apply the state the new scene implies
  const active = useActiveScene();
  useEffect(() => {
    if (active !== id) return;
    const p = getProgress(id);
    prev.current = thresholds.filter((t) => p >= t).length;
    cb.current(prev.current, p);
  }, [active, id]); // eslint-disable-line react-hooks/exhaustive-deps
}

export const TYPE_NAME: Record<DType, string> = { crude: "CRUDE", age_adjusted: "AGE-ADJUSTED" };
export const areaWord = (w: Weighting) => (w === "PEOPLE" ? "AREA = ADULTS" : "AREA = ONE COUNTY EACH");

/** `{{measure.label}} · {{TYPE}} · {{year}} BRFSS · PLACES 2025` plus the area line */
export function Caption({ m, type, weight, smoothed }: { m: MeasureInfo; type: DType; weight: Weighting; smoothed?: boolean }) {
  return (
    <p className="caption mono-label">
      {m.label.toUpperCase()} · {TYPE_NAME[type]} · {m.year} BRFSS · PLACES 2025
      <br />
      {areaWord(weight)} · {smoothed ? "AQUA = EB-SMOOTHED · DERIVED" : `BRIGHTER = MORE ADULTS REPORT ${m.short_label.toUpperCase()}`}
    </p>
  );
}

/** 7 swatches (never a gradient bar) with the decile values at stops 1, 4 and 7 */
export function Legend({ knots, smoothed, unit = "%" }: { knots: number[]; smoothed?: boolean; unit?: string }) {
  const ramp = smoothed ? AQUA : VIOLET;
  const at = (i: number) => (knots.length ? `${knots[Math.round((i / 6) * (knots.length - 1))]!.toFixed(1)}${unit}` : "");
  return (
    <div className="legend" aria-label="Colour legend, seven steps of the national distribution">
      <div className="legend__sw">{ramp.map((c) => <i key={c} style={{ background: c }} />)}</div>
      <div className="legend__lab mono-label"><span>{at(0)}</span><span>{at(3)}</span><span>{at(6)}</span></div>
    </div>
  );
}

export function Column({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`scene-col ${className}`}>{children}</div>;
}
/** the lower block of a scene column: inline on D, a scrim panel above the nav on T and M (text never sits on cells) */
export function Lower({ children }: { children: ReactNode }) { return <div className="scene-lower">{children}</div>; }
export const SourceFoot = () => <p className="scene-foot mono-label">CDC PLACES 2025 RELEASE · CENSUS PEP 2025 · CMS POS Q2 2026 · CDC NHSN · MODEL-BASED ESTIMATES, NOT COUNTS</p>;
