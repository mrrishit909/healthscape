/** P08 colour semantics (VISUAL_DESIGN "Colour semantics"): two luminance-matched 7-stop ramps. */
export const VIOLET = ["#7A3BEE", "#8F5BF3", "#A47CF6", "#BA9DF9", "#CFBFFB", "#E5DFFD", "#FFFFFF"] as const;
export const AQUA = ["#267267", "#2F897B", "#39A293", "#45BFAD", "#66DBC8", "#BFECE3", "#FFFFFF"] as const;
export type Ramp = readonly string[];

const hex = (c: string): [number, number, number] => { const n = parseInt(c.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
const cache = new Map<Ramp, [number, number, number][]>();
const rgbs = (r: Ramp) => { let v = cache.get(r); if (!v) { v = r.map(hex); cache.set(r, v); } return v; };

/** t in 0..1 (decile position / 10) mapped continuously onto the 7 stops */
export function rampRGB(ramp: Ramp, t: number): [number, number, number] {
  const s = rgbs(ramp);
  const f = Math.min(1, Math.max(0, t)) * (s.length - 1);
  const i = Math.min(s.length - 2, Math.floor(f)), u = f - i;
  const a = s[i]!, b = s[i + 1]!;
  return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u];
}
export const rampCss = (ramp: Ramp, t: number, k = 1) => {
  const [r, g, b] = rampRGB(ramp, t);
  return `rgb(${Math.round(r * k)},${Math.round(g * k)},${Math.round(b * k)})`;
};
