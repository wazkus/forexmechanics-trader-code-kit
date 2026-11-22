"""Position sizing with downward lot-step rounding and explicit execution costs.

Matches ForexMechanics Calculator Engine 3.1.0 (`position` calculator).
Analytical aid only; never rounds volume upward past the planned risk budget.
"""

from __future__ import annotations
import math


def round_lots_down(raw_lots: float, step: float) -> float:
    """Round raw lot size DOWN to exact multiples of `step`."""
    if not (math.isfinite(raw_lots) and math.isfinite(step) and step > 0):
        raise ValueError("raw_lots and step must be finite and step > 0")
    return round(math.floor(raw_lots / step + 1e-10) * step, 8)


def calculate_position_size(
    *,
    balance: float,
    risk_pct: float,
    stop_pips: float,
    pip_value_per_lot: float,
    step: float = 0.01,
    min_lot: float | None = None,
    contract: float = 100_000.0,
    spread_pips: float = 0.0,
    slippage_pips: float = 0.0,
    commission_per_lot: float = 0.0,
) -> dict[str, float]:
    """Compute downward-rounded executable lots and resulting risk budget usage."""
    if balance <= 0 or not math.isfinite(balance):
        raise ValueError("balance must be positive and finite")
    if not (0 < risk_pct <= 100):
        raise ValueError("risk_pct must lie in (0, 100]")
    if stop_pips <= 0 or pip_value_per_lot <= 0 or contract <= 0 or step <= 0:
        raise ValueError("stop_pips, pip_value_per_lot, contract and step must be positive")
    if min(spread_pips, slippage_pips, commission_per_lot) < 0:
        raise ValueError("execution costs cannot be negative")

    eff_min = step if min_lot is None else float(min_lot)
    if eff_min < 0:
        raise ValueError("min_lot cannot be negative")

    budget = balance * risk_pct / 100.0
    cost_per_lot = (spread_pips + slippage_pips) * pip_value_per_lot + commission_per_lot
    per_lot_risk = stop_pips * pip_value_per_lot + cost_per_lot
    theoretical = budget / per_lot_risk
    lots = round_lots_down(theoretical, step)
    if lots * per_lot_risk > budget + max(1e-9, budget * 1e-12):
        lots = round_lots_down(max(0.0, lots - step), step)
    if lots < eff_min:
        lots = 0.0

    return {
        "lots": lots,
        "theoretical": theoretical,
        "budget": budget,
        "actualRisk": lots * per_lot_risk,
        "units": lots * contract,
        "costs": lots * cost_per_lot,
        "minLot": eff_min,
    }


if __name__ == "__main__":
    print(calculate_position_size(
        balance=10_000, risk_pct=1.0, stop_pips=20.0, pip_value_per_lot=10.0,
        spread_pips=1.0, commission_per_lot=7.0,
    ))
