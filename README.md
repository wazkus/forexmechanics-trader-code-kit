# ForexMechanics Trader Code Kit (v1.5.0)

Open-source, verifiable analytical tools accompanying the [ForexMechanics.com](https://forexmechanics.com/) curriculum and calculators.

> **Analytical tools, not trading signals or execution bots.** None of these scripts places orders, predicts prices, or certifies trading readiness.

## Contents

### Python 3 modules (`python/`, standard library only — zero external dependencies)
- [`python/position_sizing.py`](python/position_sizing.py) — Risk-budget lot sizing with downward rounding to broker `step`, spread/slippage/commission costs, and `min_lot` gating (parity with [Position Size Calculator](https://forexmechanics.com/tools/position-size-calculator/)).
- [`python/expectancy_costs.py`](python/expectancy_costs.py) — Gross & net R expectancy, pre-cost & post-cost break-even win rates, 100-trade linear projection, and 95% Wilson win-rate confidence interval (parity with [Expectancy Calculator](https://forexmechanics.com/tools/expectancy-calculator/)).
- [`python/risk_of_ruin_mc.py`](python/risk_of_ruin_mc.py) — Fixed-fractional Monte Carlo equity path simulator using exact `xorshift32` parity with ForexMechanics Engine 3.1.0 ([Monte Carlo Simulator](https://forexmechanics.com/tools/monte-carlo-simulator/)).
- [`python/prop_challenge_sim.py`](python/prop_challenge_sim.py) — Deterministic Prop Firm Challenge simulator supporting `static`, `trail`, and `trail-be` drawdown rules, 1-phase and 2-phase evaluations, daily loss limits, and expected attempt fees ([Prop Challenge Calculator](https://forexmechanics.com/tools/prop-challenge-calculator/)).
- [`python/journal_metrics.py`](python/journal_metrics.py) — Zero-dependency CSV trading journal auditor matching [Toolkit Add-on F](https://forexmechanics.com/trading-journal-spreadsheet/) (`win_rate`, `profit_factor`, `expectancy_R`, `sum_R`, `max_drawdown_R` measured from `0 R`).

### MetaTrader 5 (`mql5/`)
- [`mql5/FM_PositionSizer.mq5`](mql5/FM_PositionSizer.mq5) — Educational MQL5 calculation script that inspects symbol `SYMBOL_VOLUME_STEP`, `SYMBOL_VOLUME_MIN`, and `SYMBOL_TRADE_TICK_VALUE` to print downside-rounded lots without placing any order.

### TradingView Pine Script v6 (`pinescript/`)
- [`pinescript/fm_daily_range_atr.pine`](pinescript/fm_daily_range_atr.pine) — Daily range vs daily `ATR(14)` awareness panel (`lookahead=barmerge.lookahead_off`) from [Trader Code Kit S5](https://forexmechanics.com/toolkit/trader-code-kit/#s5).
- [`pinescript/fm_session_windows.pine`](pinescript/fm_session_windows.pine) — Plan session highlighting and window-close alert from [Trader Code Kit S6](https://forexmechanics.com/toolkit/trader-code-kit/#s6).

## Quick Verification (Python 3.11+)

```bash
python -m unittest discover -s tests -v
```

When Node.js is available on `PATH` and paired with `../../ENG/tools/calculator-core.js`, the parity suite also cross-checks Python outputs directly against the live JavaScript calculator engine.

## License & Citation
- **Code license:** MIT ([LICENSE](LICENSE))
- **Citation metadata:** [CITATION.cff](CITATION.cff)
- **Editorial source:** Jarosław Wasiński — [https://forexmechanics.com/author/jaroslaw-wasinski/](https://forexmechanics.com/author/jaroslaw-wasinski/)
