/** The Ward (S06, SIMULATED): c equal-area bed cells as annular sectors, plus the queue as a straight row beside it. */
export interface WardCell { a0: number; a1: number; r0: number; r1: number }
const S = 3; // sectors in ring 0; ring k holds S*(2k+1) equal-area cells

export function wardCells(c: number): { cells: WardCell[]; rings: number } {
  const cells: WardCell[] = [];
  let k = 0;
  while (cells.length < c) {
    const n = S * (2 * k + 1);
    for (let j = 0; j < n && cells.length < c; j++) cells.push({ a0: (j / n) * Math.PI * 2, a1: ((j + 1) / n) * Math.PI * 2, r0: Math.sqrt(k), r1: Math.sqrt(k + 1) });
    k++;
  }
  return { cells, rings: k };
}
/** unit radius so that the outermost ring ends at 1 */
export const wardUnit = (rings: number) => 1 / Math.sqrt(rings);

export interface WardDraw {
  cx: number; cy: number; R: number; c: number;
  lit: number; added: number; queue: number; queueMore: number; alpha: number;
}
export function drawWard(ctx: CanvasRenderingContext2D, w: WardDraw, hatch: CanvasPattern | null) {
  const { cells, rings } = wardCells(w.c);
  const u = wardUnit(rings) * w.R;
  ctx.save();
  ctx.globalAlpha = w.alpha;
  const gap = Math.max(1.4, w.R / 150);
  for (let i = 0; i < cells.length; i++) {
    const q = cells[i]!;
    ctx.beginPath();
    const r0 = q.r0 * u + gap / 2, r1 = q.r1 * u - gap / 2;
    const m = (r1 + r0) / 2, da = gap / 2 / Math.max(m, 1);
    ctx.arc(w.cx, w.cy, r1, q.a0 + da, q.a1 - da);
    ctx.arc(w.cx, w.cy, Math.max(0, r0), q.a1 - da, q.a0 + da, true);
    ctx.closePath();
    const occupied = i < w.lit, extra = i >= w.lit && i < w.lit + w.added;
    ctx.fillStyle = occupied ? "#E5DFFD" : extra ? "#E5DFFD" : "rgba(255,255,255,0.05)";
    ctx.fill();
    if (!occupied && !extra) { ctx.strokeStyle = "rgba(164,124,246,0.45)"; ctx.lineWidth = 1; ctx.stroke(); }
    if (extra && hatch) { ctx.fillStyle = hatch; ctx.fill(); ctx.globalAlpha = w.alpha * 0.55; ctx.fillStyle = "#690DE2"; ctx.fill(); ctx.globalAlpha = w.alpha; }
  }
  // the queue: hollow dashed squares in a straight row beside the Ward (under it where the frame has no room to its right), never on the rim
  const side = Math.max(10, Math.min(22, w.R / 9));
  const vw = typeof innerWidth === "number" ? innerWidth : 1440;
  const right = w.cx + w.R + 32;
  const beside = right + 6 * (side + 6) < vw - 16;
  const per = beside ? Math.max(1, Math.floor((vw - right - 24) / (side + 6))) : Math.max(1, Math.floor((w.R * 2) / (side + 6)));
  const x0 = beside ? right : w.cx - (Math.min(w.queue, per) * (side + 6)) / 2;
  const y0 = beside ? w.cy - side / 2 : w.cy + w.R + 18;
  ctx.strokeStyle = "rgba(255,255,255,0.85)"; ctx.lineWidth = 1.2; ctx.setLineDash([3, 3]);
  for (let q = 0; q < w.queue; q++) {
    const row = Math.floor(q / per), col = q % per;
    ctx.strokeRect(x0 + col * (side + 6), y0 + row * (side + 6), side, side);
  }
  ctx.setLineDash([]);
  ctx.restore();
}
