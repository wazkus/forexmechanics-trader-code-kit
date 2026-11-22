"""Verification & JS-engine parity tests for ForexMechanics Trader Code Kit."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from expectancy_costs import calculate_expectancy  # noqa: E402
from journal_metrics import compute_metrics, load_journal_csv  # noqa: E402
from position_sizing import calculate_position_size  # noqa: E402
from prop_challenge_sim import simulate_prop_challenge  # noqa: E402
from risk_of_ruin_mc import simulate_monte_carlo  # noqa: E402

JS_CORE = Path(r"x:\MyBank.pl\forex\ENG\tools\calculator-core.js")


class TestTraderCodeKit(unittest.TestCase):
    def test_position_sizing_rounds_down(self):
        r = calculate_position_size(
            balance=10_000,
            risk_pct=1.0,
            stop_pips=20.0,
            pip_value_per_lot=10.0,
            spread_pips=1.0,
            commission_per_lot=7.0,
        )
        # 100 / ((20 + 1)*10 + 7) = 100 / 217 = 0.460829 -> 0.46 lots -> $99.82 <= $100
        self.assertEqual(r["lots"], 0.46)
        self.assertAlmostEqual(r["actualRisk"], 99.82, places=6)
        self.assertLessEqual(r["actualRisk"], r["budget"])

    def test_expectancy_and_breakeven(self):
        r = calculate_expectancy(win_pct=45.0, reward_r=1.8, loss_r=1.0, cost_r=0.1, trades=100)
        self.assertAlmostEqual(r["gross"], 0.26, places=9)
        self.assertAlmostEqual(r["net"], 0.16, places=9)
        self.assertAlmostEqual(r["breakEven"], (1.1 / 2.8) * 100.0, places=9)

    def test_journal_metrics_drawdown_starts_at_zero(self):
        csv_text = (
            "trade_id;close_time_utc;setup;setup_class;r_net;error_code\n"
            "2026-041;2026-07-08 13:15;breakout;A+;-1,00;5\n"
            "2026-042;2026-07-09 16:40;mean-rev;B;-1,08;3\n"
            "2026-043;2026-07-10 09:05;breakout;A+;1,83;0\n"
            "2026-044;2026-07-13 12:20;breakout;B;0,00;0\n"
            "2026-045;2026-07-14 14:30;mean-rev;C;2,40;0\n"
            "2026-046;;breakout;B;;\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "journal.csv"
            p.write_text(csv_text, encoding="utf-8")
            recs, skipped = load_journal_csv(p, delimiter=";", decimal=",")
            self.assertEqual(skipped, 1)
            m = compute_metrics([float(r["r_net"]) for r in recs])
            self.assertEqual(m["trades"], 5)
            self.assertEqual(m["win_rate"], 0.4)
            self.assertEqual(m["profit_factor"], 2.03)
            self.assertEqual(m["expectancy_R"], 0.43)
            self.assertEqual(m["sum_R"], 2.15)
            self.assertEqual(m["max_drawdown_R"], 2.08)

    def test_exact_parity_with_js_engine(self):
        node = shutil.which("node")
        if not node or not JS_CORE.exists():
            self.skipTest("Node.js or JS calculator-core.js not present")

        script = r"""
const C = require(process.env.JS_CORE);
const pos = C.calculate('position', { balance: 10000, risk: 1, stop: 20, pip: 10, step: 0.01, minLot: 0.01, contract: 100000, spread: 1, slippage: 0.5, commission: 7 });
const exp = C.calculate('expectancy', { win: 45, reward: 1.8, loss: 1, cost: 0.1, trades: 100 });
const mc  = C.simulate('monte', { win: 45, reward: 1.5, risk: 1, trades: 200, sims: 500, ruin: 50, cost: 0.05, seed: 42 });
const pr1 = C.simulate('prop', { win: 45, reward: 1.5, risk: 1, tpd: 2, target: 8, target2: 5, maxDD: 10, ddtype: 'static', daily: 5, days: 0, horizon: 500, sims: 500, cost: 0.05, seed: 42 });
const pr2 = C.simulate('prop', { win: 45, reward: 1.5, risk: 1, tpd: 2, target: 10, target2: 0, maxDD: 6, ddtype: 'trail', daily: 4, days: 0, horizon: 500, sims: 500, cost: 0.05, seed: 42 });
console.log(JSON.stringify({ pos, exp, mc: { ...mc, curves: undefined }, pr1: { lower: pr1.lower, p1: pr1.p1.pass, p2: pr1.p2.pass }, pr2: { lower: pr2.lower, dd: pr2.p1.drawdown, med: pr2.p1.medianDays } }));
"""
        env = dict(os.environ, JS_CORE=str(JS_CORE))
        out = subprocess.check_output([node, "-e", script], env=env, text=True)
        js = json.loads(out)

        py_pos = calculate_position_size(balance=10000, risk_pct=1, stop_pips=20, pip_value_per_lot=10, step=0.01, min_lot=0.01, contract=100000, spread_pips=1, slippage_pips=0.5, commission_per_lot=7)
        self.assertEqual(py_pos["lots"], js["pos"]["lots"])
        self.assertAlmostEqual(py_pos["actualRisk"], js["pos"]["actualRisk"], places=9)

        py_exp = calculate_expectancy(win_pct=45, reward_r=1.8, loss_r=1, cost_r=0.1, trades=100)
        self.assertAlmostEqual(py_exp["net"], js["exp"]["net"], places=12)
        self.assertAlmostEqual(py_exp["interval"][0], js["exp"]["interval"][0], places=12)

        py_mc = simulate_monte_carlo(win_pct=45, reward_r=1.5, risk_pct=1, trades=200, sims=500, ruin_pct=50, cost_r=0.05, seed=42)
        self.assertAlmostEqual(py_mc["ruin"], js["mc"]["ruin"], places=12)
        self.assertAlmostEqual(py_mc["median"], js["mc"]["median"], places=9)
        self.assertAlmostEqual(py_mc["dd95"], js["mc"]["dd95"], places=9)

        py_pr1 = simulate_prop_challenge(win_pct=45, reward_r=1.5, risk_pct=1, trades_per_day=2, target_pct=8, target2_pct=5, max_dd_pct=10, dd_type="static", daily_pct=5, days_limit=0, horizon_days=500, sims=500, cost_r=0.05, seed=42)
        self.assertAlmostEqual(py_pr1["lower"], js["pr1"]["lower"], places=12)
        self.assertAlmostEqual(py_pr1["p1"]["pass"], js["pr1"]["p1"], places=12)
        self.assertAlmostEqual(py_pr1["p2"]["pass"], js["pr1"]["p2"], places=12)

        py_pr2 = simulate_prop_challenge(win_pct=45, reward_r=1.5, risk_pct=1, trades_per_day=2, target_pct=10, target2_pct=0, max_dd_pct=6, dd_type="trail", daily_pct=4, days_limit=0, horizon_days=500, sims=500, cost_r=0.05, seed=42)
        self.assertAlmostEqual(py_pr2["lower"], js["pr2"]["lower"], places=12)
        self.assertAlmostEqual(py_pr2["p1"]["drawdown"], js["pr2"]["dd"], places=12)
        self.assertEqual(py_pr2["p1"]["medianDays"], js["pr2"]["med"])


if __name__ == "__main__":
    unittest.main()
