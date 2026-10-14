/** The S00 Division and Relight timeline (VISUAL_DESIGN S00, MOTION_SYSTEM 5.1) as a pure function of t in ms. */
const clamp = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
export interface Phase { seamRegion: number; seamState: number; seamCounty: number; hatch: number; relight: (xNorm: number) => number; colored: boolean }
export function phaseAt(t: number): Phase {
  return {
    seamRegion: clamp((t - 700) / 700), seamState: clamp((t - 1300) / 700), seamCounty: clamp((t - 1900) / 600),
    hatch: clamp((t - 3400) / 500),
    relight: (x) => clamp((t - 2300 - x * 900) / 350),
    colored: t >= 2300,
  };
}
export const FULL: Phase = { seamRegion: 1, seamState: 1, seamCounty: 1, hatch: 1, relight: () => 1, colored: true };
/** S08 echo: 1200 ms fuse (county, then state, then region seams close), 400 ms hold, then the opening again. */
export const ECHO_FUSE = 1200, ECHO_HOLD = 400, ECHO_TOTAL = ECHO_FUSE + ECHO_HOLD + 4600 - 600;
export function echoAt(te: number): { phase: Phase; fuse: number } {
  if (te < 0) return { phase: FULL, fuse: 0 };
  if (te < ECHO_FUSE) {
    const u = te / ECHO_FUSE;
    return { phase: { seamCounty: clamp(1 - u * 3), seamState: clamp(1 - (u - 0.2) * 2.5), seamRegion: clamp(1 - (u - 0.5) * 2), hatch: 1 - u, relight: () => 1, colored: true }, fuse: u };
  }
  if (te < ECHO_FUSE + ECHO_HOLD) return { phase: { seamCounty: 0, seamState: 0, seamRegion: 0, hatch: 0, relight: () => 0, colored: false }, fuse: 1 };
  const t = te - ECHO_FUSE - ECHO_HOLD + 600; // the opening's own cadence from its undivided disc
  return t >= 4600 ? { phase: FULL, fuse: 0 } : { phase: phaseAt(t), fuse: 0 };
}
