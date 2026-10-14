/** Erlang-C / Erlang-B queue for one pooled unit of c beds (capacity_model.json "algorithm"). SIMULATED teaching model. */
export interface QueueInput { c: number; lambda_per_day: number; los_days: number }
export interface QueueResult {
  stable: boolean; offered_load: number; rho: number;
  p_wait: number | null; wq_days: number | null; ws_days: number | null; lq: number | null; ls: number | null;
  p_block: number; blocked_per_day: number;
}

export function queue({ c, lambda_per_day, los_days }: QueueInput): QueueResult {
  const a = lambda_per_day * los_days;
  let B = 1; // Erlang-B by recursion, no factorials
  for (let k = 1; k <= c; k++) B = (a * B) / (k + a * B);
  const rho = a / c;
  const base = { offered_load: a, rho, p_block: B, blocked_per_day: lambda_per_day * B };
  if (a >= c) return { stable: false, ...base, p_wait: null, wq_days: null, ws_days: null, lq: null, ls: null };
  const p_wait = B / (1 - rho * (1 - B));
  const wq = (p_wait * los_days) / (c - a);
  const lq = lambda_per_day * wq;
  return { stable: true, ...base, p_wait, wq_days: wq, ws_days: wq + los_days, lq, ls: lq + a };
}

/** Scenario controls to queue inputs: occupancy is the offered load per bed, surge scales arrivals. */
export function fromScenario(c: number, losDays: number, occupancy: number, surge: number): QueueInput {
  return { c, los_days: losDays, lambda_per_day: (occupancy * c * surge) / losDays };
}
