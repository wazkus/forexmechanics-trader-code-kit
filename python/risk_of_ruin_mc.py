"""Deterministic Monte Carlo fixed-fractional risk-of-ruin simulator.

Matches ForexMechanics Calculator Engine 3.1.0 (`monte` simulator) including exact xorshift32 PRNG.
"""

from __future__ import annotations
import math
from expectancy_costs import wilson_interval


def xorshift32(seed: int):
    """Exact 32-bit xorshift matching ForexMechanics JS calculator-core.js."""
    s = (int(seed) & 0xFFFFFFFF) or 0x9E3779B9
    while True:
        s ^= (s << 13) & 0xFFFFFFFF
        s ^= (s >> 17) & 0xFFFFFFFF
        s ^= (s << 5) & 0xFFFFFFFF
        s &= 0xFFFFFFFF
        yield s / 4294967296.0


def quantile(sorted_vals: list[float], p: float) -> float:
    """Linear quantile matching calculator-core.js quantile(a, p)."""
    idx = (len(sorted_vals) - 1) * p
    lo = math.floor(idx)
    hi = math.ceil(idx)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (idx - lo)


def simulate_monte_carlo(
    *,
    win_pct: float,
    reward_r: float,
    risk_pct: float,
    trades: int,
    sims: int = 500,
    ruin_pct: float = 50.0,
    cost_r: float = 0.0,
    seed: int = 42,
) -> dict[str, object]:
    """Run fixed-fractional Monte Carlo paths and report ruin, median and drawdowns."""
    if sims * trades > 5_000_000:
        raise ValueError("workLimit exceeded: sims * trades must be <= 5,000,000")
    if not (0.0 <= win_pct <= 100.0) or risk_pct <= 0 or sims < 1 or trades < 1:
        raise ValueError("invalid simulation parameter")

    rng = xorshift32(seed)
    w = win_pct / 100.0
    finals: list[float] = []
    dds: list[float] = []
    ruined = 0
    profitable = 0

    for _ in range(sims):
        equity = 100.0
        peak = 100.0
        max_dd = 0.0
        hit = (ruin_pct == 0.0)
        for _t in range(trades):
            change = (reward_r if next(rng) < w else -1.0) - cost_r
            equity = max(0.0, equity * (1.0 + risk_pct / 100.0 * change))
            if equity > peak:
                peak = equity
            dd = (peak - equity) / peak * 100.0
            if dd > max_dd:
                max_dd = dd
            if equity <= 100.0 - ruin_pct:
                hit = True
        finals.append(equity)
        dds.append(max_dd)
        if hit:
            ruined += 1
        if equity > 100.0:
            profitable += 1

    finals.sort()
    dds.sort()
    return {
        "ruin": ruined / sims,
        "ruinInterval": wilson_interval(ruined, sims),
        "profitable": profitable / sims,
        "median": quantile(finals, 0.5),
        "p05": quantile(finals, 0.05),
        "p95": quantile(finals, 0.95),
        "avgDD": sum(dds) / sims,
        "worstDD": dds[-1],
        "dd95": quantile(dds, 0.95),
    }


if __name__ == "__main__":
    print(simulate_monte_carlo(win_pct=45, reward_r=1.5, risk_pct=1.0, trades=200, sims=500, ruin_pct=50, cost_r=0.05, seed=42))
