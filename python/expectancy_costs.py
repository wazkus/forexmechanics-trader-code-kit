"""Gross and net expectancy, break-even thresholds and 95% Wilson win-rate interval.

Matches ForexMechanics Calculator Engine 3.1.0 (`expectancy` calculator).
"""

from __future__ import annotations
import math


def wilson_interval(k: float, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a binomial proportion."""
    if n < 1:
        raise ValueError("trades count n must be >= 1")
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half_width = z * math.sqrt(max(0.0, p * (1.0 - p) / n + z2 / (4.0 * n * n))) / denom
    return (max(0.0, center - half_width), min(1.0, center + half_width))


def calculate_expectancy(
    *,
    win_pct: float,
    reward_r: float,
    loss_r: float = 1.0,
    cost_r: float = 0.0,
    trades: int = 100,
) -> dict[str, object]:
    """Compute gross/net expectancy in R and break-even win rates before/after cost."""
    if not (0.0 <= win_pct <= 100.0):
        raise ValueError("win_pct must lie in [0, 100]")
    if reward_r < 0 or loss_r <= 0 or cost_r < 0 or trades < 1:
        raise ValueError("invalid payoff, cost or trade count parameter")

    w = win_pct / 100.0
    gross = w * reward_r - (1.0 - w) * loss_r
    net = gross - cost_r
    be_gross = 100.0 * loss_r / (reward_r + loss_r)
    be_net = 100.0 * (loss_r + cost_r) / (reward_r + loss_r)
    lo, hi = wilson_interval(w * trades, trades)

    return {
        "gross": gross,
        "net": net,
        "breakEvenGross": be_gross,
        "breakEven": be_net,
        "expected100": 100.0 * net,
        "interval": (lo, hi),
        "sample": trades,
    }


if __name__ == "__main__":
    print(calculate_expectancy(win_pct=45.0, reward_r=1.8, loss_r=1.0, cost_r=0.1, trades=100))
