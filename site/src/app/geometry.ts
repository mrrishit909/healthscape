/** Geometry states (VISUAL_DESIGN 3.3). c = disc centre in CSS px, R = radius. Scaled from the reference frames. */
export type Cls = "D" | "T" | "M";
export interface Geo { c: [number, number]; R: number }
export interface Layout { cls: Cls; w: number; h: number; G0: Geo; G1: Geo; G2: Geo; G4: Geo; G5: Geo }

const REF = { D: [1440, 900], T: [768, 1024], M: [390, 844] } as const;
const G = {
  D: { G0: { c: [980, 520], R: 640 }, G1: { c: [1140, 560], R: 420 }, G2: { c: [1060, 500], R: 460 }, G4: { c: [1060, 470], R: 340 }, G5: { c: [440, 520], R: 360 } },
  T: { G0: { c: [470, 650], R: 620 }, G1: { c: [500, 760], R: 340 }, G2: { c: [420, 700], R: 380 }, G4: { c: [384, 660], R: 300 }, G5: { c: [384, 400], R: 300 } },
  M: { G0: { c: [195, 700], R: 520 }, G1: { c: [195, 720], R: 300 }, G2: { c: [195, 560], R: 300 }, G4: { c: [195, 520], R: 210 }, G5: { c: [195, 330], R: 220 } },
} as const;

export const classOf = (w: number): Cls => (w < 768 ? "M" : w < 1024 ? "T" : "D");

export function layout(w: number, h: number): Layout {
  const cls = classOf(w);
  const [rw, rh] = REF[cls];
  const sx = w / rw, sy = h / rh, sr = Math.min(sx, sy);
  const f = (g: { c: readonly [number, number]; R: number }): Geo => ({ c: [g.c[0] * sx, g.c[1] * sy], R: g.R * sr });
  return { cls, w, h, G0: f(G[cls].G0), G1: f(G[cls].G1), G2: f(G[cls].G2), G4: f(G[cls].G4), G5: f(G[cls].G5) };
}

/** camera move: centre linear, radius in log space (VISUAL_DESIGN 3.3 "Interpolation") */
export function mix(a: Geo, b: Geo, t: number): Geo {
  const u = Math.min(1, Math.max(0, t));
  return { c: [a.c[0] + (b.c[0] - a.c[0]) * u, a.c[1] + (b.c[1] - a.c[1]) * u], R: Math.exp(Math.log(a.R) + (Math.log(b.R) - Math.log(a.R)) * u) };
}
