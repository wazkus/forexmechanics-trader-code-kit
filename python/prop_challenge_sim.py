"""Deterministic Prop Firm Challenge Monte Carlo simulator.

Matches ForexMechanics Calculator Engine 3.1.0 (`prop` simulator) bit-for-bit.
Models fixed initial-balance risk%, daily drawdown cap, total static/trailing drawdown and phase horizon.
"""

from __future__ import annotations
from expectancy_costs import wilson_interval
from risk_of_ruin_mc import xorshift32, quantile


def simulate_prop_challenge(
    *,
    win_pct: float,
    reward_r: float,
    risk_pct: float,
    target_pct: float = 8.0,
    target2_pct: float = 5.0,
    max_dd_pct: float = 10.0,
    dd_type: str = "static",
    daily_pct: float = 5.0,
    days_limit: int = 0,
    horizon_days: int = 500,
    trades_per_day: int = 2,
    sims: int = 2000,
    cost_r: float = 0.05,
    seed: int = 42,
) -> dict[str, object]:
    """Run independent phase-1 (and optional phase-2) evaluation simulations."""
    if dd_type not in ("static", "trail", "trail-be"):
        raise ValueError("dd_type must be 'static', 'trail', or 'trail-be'")
    cap = days_limit or horizon_days
    phases = 2 if target2_pct > 0 else 1
    if cap * trades_per_day * sims * phases > 5_000_000:
        raise ValueError("workLimit exceeded: cap * trades_per_day * sims * phases > 5,000,000")

    rng = xorshift32(seed)
    w = win_pct / 100.0

    def run_phase(goal: float) -> dict[str, object]:
        passed = drawdown = daily_fail = time_fail = unresolved = 0
        pass_days: list[int] = []
        for _ in range(sims):
            eq = 100.0
            peak = 100.0
            floor = 100.0 - max_dd_pct
            outcome = ""
            day_count = 0
            for d in range(cap):
                if outcome:
                    break
                day_count = d + 1
                day_start = eq
                for _t in range(trades_per_day):
                    eq += risk_pct * ((reward_r if next(rng) < w else -1.0) - cost_r)
                    if eq > peak:
                        peak = eq
                    if dd_type == "trail":
                        if peak - max_dd_pct > floor:
                            floor = peak - max_dd_pct
                    elif dd_type == "trail-be":
                        cand = min(100.0, peak - max_dd_pct)
                        if cand > floor:
                            floor = cand
                    if eq <= floor + 1e-10:
                        outcome = "dd"
                    elif daily_pct > 0 and day_start - eq >= daily_pct - 1e-10:
                        outcome = "daily"
                    elif eq >= 100.0 + goal - 1e-10:
                        outcome = "pass"
                    if outcome:
                        break
            if outcome == "pass":
                passed += 1
                pass_days.append(day_count)
            elif outcome == "dd":
                drawdown += 1
            elif outcome == "daily":
                daily_fail += 1
            elif days_limit > 0:
                time_fail += 1
            else:
                unresolved += 1

        pass_days.sort()
        return {
            "pass": passed / sims,
            "drawdown": drawdown / sims,
            "daily": daily_fail / sims,
            "time": time_fail / sims,
            "unresolved": unresolved / sims,
            "medianDays": quantile(pass_days, 0.5) if pass_days else None,
            "interval": wilson_interval(passed, sims),
        }

    p1 = run_phase(target_pct)
    p2 = run_phase(target2_pct) if target2_pct > 0 else None
    lower = p1["pass"] * (p2["pass"] if p2 else 1.0)
    upper = (p1["pass"] + p1["unresolved"]) * ((p2["pass"] + p2["unresolved"]) if p2 else 1.0)
    return {"p1": p1, "p2": p2, "lower": lower, "upper": upper, "horizon": cap}


if __name__ == "__main__":
    res = simulate_prop_challenge(win_pct=45, reward_r=1.5, risk_pct=1.0)
    print(f"2-step static overall={res['lower']*100:.2f}% | p1={res['p1']['pass']*100:.2f}% | p2={res['p2']['pass']*100:.2f}%")
