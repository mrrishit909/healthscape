"""M/M/c (Erlang-C) hospital-bed queue and its Erlang-B blocking companion. SIMULATED output, never a forecast.

Inputs: c beds (servers), arrival rate lam (admissions per day), mean length of stay los (days).
a = lam * los (offered load, Erlangs); rho = a / c. Stable iff a < c.
Erlang-B by the stable recursion B(0)=1, B(k) = a B(k-1) / (k + a B(k-1)) (no factorials: safe for c in the thousands).
Erlang-C (probability of waiting) = B / (1 - rho (1 - B)). Mean wait in queue Wq = C * los / (c - a). Lq = lam Wq (Little).
Mean time in system Ws = Wq + los; mean number in system Ls = Lq + a. Blocking probability P_block = Erlang-B(c, a).
"""
from __future__ import annotations

import math


def erlang_b(c: int, a: float) -> float:
    if c < 1:
        raise ValueError("c must be >= 1")
    b = 1.0
    for k in range(1, c + 1):
        b = a * b / (k + a * b)
    return b


def erlang_c(c: int, a: float) -> float | None:
    """Probability an arrival must wait; None when unstable (a >= c)."""
    if a >= c:
        return None
    b = erlang_b(c, a)
    return b / (1.0 - (a / c) * (1.0 - b))


def queue(c: int, lam: float, los: float) -> dict:
    if c < 1 or lam < 0 or los <= 0:
        raise ValueError("need c >= 1, lam >= 0, los > 0")
    a = lam * los
    rho = a / c
    stable = a < c
    pb = erlang_b(c, a)
    out = {"stable": stable, "offered_load": a, "rho": rho, "p_block": pb, "blocked_per_day": lam * pb,
           "p_wait": None, "wq_days": None, "ws_days": None, "lq": None, "ls": None}
    if stable:
        pw = erlang_c(c, a)
        wq = pw * los / (c - a)
        out.update(p_wait=pw, wq_days=wq, ws_days=wq + los, lq=lam * wq, ls=lam * wq + a)
    return out


def curve_point(c: int, rho: float) -> dict:
    """Length-of-stay-free summary (wq_over_los): P(wait), Wq/los and P(block) at utilisation rho for c beds."""
    a = rho * c
    q = queue(c, a, 1.0)
    return {"p_wait": q["p_wait"], "wq_over_los": q["wq_days"], "p_block": q["p_block"], "stable": q["stable"]}


def p_wait_direct(c: int, a: float) -> float:
    """Independent textbook evaluation (log-gamma sum) used only to cross-check the recursion in tests and validation."""
    rho = a / c
    log_t = [k * math.log(a) - math.lgamma(k + 1) for k in range(c)]
    top = c * math.log(a) - math.lgamma(c + 1) - math.log(1 - rho)
    m = max(log_t + [top])
    den = sum(math.exp(x - m) for x in log_t) + math.exp(top - m)
    return math.exp(top - m) / den
