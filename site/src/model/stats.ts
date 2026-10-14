/** Spearman rank correlation over counties with both values published (pairwise complete), average ranks for ties. */
function rank(v: number[]): number[] {
  const idx = v.map((_, i) => i).sort((a, b) => v[a]! - v[b]!);
  const r = new Array<number>(v.length);
  for (let i = 0; i < idx.length; ) {
    let j = i;
    while (j + 1 < idx.length && v[idx[j + 1]!] === v[idx[i]!]) j++;
    const avg = (i + j) / 2 + 1;
    for (let k = i; k <= j; k++) r[idx[k]!] = avg;
    i = j + 1;
  }
  return r;
}
export function spearman(a: ArrayLike<number>, sa: Uint8Array, b: ArrayLike<number>, sb: Uint8Array): { rho: number; n: number } {
  const x: number[] = [], y: number[] = [];
  for (let i = 0; i < sa.length; i++) if (sa[i] === 0 && sb[i] === 0) { x.push(a[i]!); y.push(b[i]!); }
  const n = x.length;
  if (n < 3) return { rho: NaN, n };
  const rx = rank(x), ry = rank(y);
  let mx = 0, my = 0;
  for (let i = 0; i < n; i++) { mx += rx[i]!; my += ry[i]!; }
  mx /= n; my /= n;
  let sxy = 0, sxx = 0, syy = 0;
  for (let i = 0; i < n; i++) { const dx = rx[i]! - mx, dy = ry[i]! - my; sxy += dx * dy; sxx += dx * dx; syy += dy * dy; }
  return { rho: sxy / Math.sqrt(sxx * syy), n };
}
/** share of counties on the same side of both medians (the S05 agreement), strict greater-than as in correlations.concordance_rule */
export function concordance(a: ArrayLike<number>, sa: Uint8Array, medA: number, b: ArrayLike<number>, sb: Uint8Array, medB: number) {
  let conc = 0, n = 0;
  for (let i = 0; i < sa.length; i++) if (sa[i] === 0 && sb[i] === 0) { n++; if ((a[i]! > medA) === (b[i]! > medB)) conc++; }
  return { concordant: conc, n };
}
