"""Zero-dependency CSV trading journal auditor matching ForexMechanics Add-on F.

Expects `r_net` (already net of spread, commission and swap) and chronological `close_time_utc`.
Open trades with empty `r_net` and empty `close_time_utc` are skipped; closed rows missing `r_net` fail loudly.
"""

from __future__ import annotations
import csv
import datetime as dt
import math
from pathlib import Path


REQUIRED_COLS = ("r_net", "setup", "setup_class", "error_code", "close_time_utc")


def load_journal_csv(path: str | Path, delimiter: str = ",", decimal: str = ".", encoding: str = "utf-8-sig") -> tuple[list[dict[str, object]], int]:
    """Validate and sort closed journal records by UTC close timestamp."""
    with open(path, encoding=encoding, newline="") as fh:
        reader = csv.reader(fh, delimiter=delimiter, strict=True)
        header = next(reader, None)
        if not header:
            raise ValueError("Cannot read CSV: header is empty")
        if any(not h or h != h.strip() for h in header):
            raise ValueError("Empty or whitespace-padded column name in CSV header")
        if len(set(header)) != len(header):
            raise ValueError("Duplicate columns found in CSV header")
        for req in REQUIRED_COLS:
            if req not in header:
                raise ValueError(f"Missing required column: {req}")

        records: list[dict[str, object]] = []
        open_skipped = 0
        for row_idx, row in enumerate(reader, start=1):
            if not row or all(not c.strip() for c in row):
                continue
            if len(row) != len(header):
                raise ValueError(f"Record {row_idx}: expected {len(header)} fields, got {len(row)}")
            rec = dict(zip(header, row))
            raw_r = str(rec["r_net"]).strip()
            raw_ts = str(rec["close_time_utc"]).strip()
            if not raw_r and not raw_ts:
                open_skipped += 1
                continue
            if raw_ts and not raw_r:
                raise ValueError(f"Record {row_idx}: close_time_utc present without r_net")
            try:
                r_val = float(raw_r.replace(decimal, ".")) if decimal != "." else float(raw_r)
            except ValueError as exc:
                raise ValueError(f"Record {row_idx}: invalid r_net '{raw_r}'") from exc
            if not math.isfinite(r_val):
                raise ValueError(f"Record {row_idx}: non-finite r_net")
            if not raw_ts:
                raise ValueError(f"Record {row_idx}: closed trade missing close_time_utc")
            try:
                ts_norm = raw_ts.replace(" ", "T")
                if ts_norm.endswith("Z"):
                    ts_norm = ts_norm[:-1] + "+00:00"
                parsed = dt.datetime.fromisoformat(ts_norm)
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=dt.timezone.utc)
                else:
                    parsed = parsed.astimezone(dt.timezone.utc)
            except ValueError as exc:
                raise ValueError(f"Record {row_idx}: unreadable close_time_utc '{raw_ts}'") from exc
            records.append({**rec, "r_net": r_val, "_ts": parsed, "_seq": row_idx})

    records.sort(key=lambda x: (x["_ts"], x["_seq"]))
    return records, open_skipped


def compute_metrics(r_series: list[float]) -> dict[str, object]:
    """Compute core journal metrics; drawdown curve starts from 0 R peak."""
    n = len(r_series)
    if n == 0:
        raise ValueError("No valid closed trades to measure")
    if any(not math.isfinite(x) for x in r_series):
        raise ValueError("All r_net values must be finite")

    wins = [x for x in r_series if x > 0]
    losses = [x for x in r_series if x < 0]
    cum = 0.0
    peak = 0.0  # Starts at 0 R so an initial -1R loss is immediately a 1R drawdown.
    max_dd = 0.0
    for val in r_series:
        cum += val
        if cum > peak:
            peak = cum
        dd = peak - cum
        if dd > max_dd:
            max_dd = dd

    total = math.fsum(r_series)
    pf = None if not losses else round(math.fsum(wins) / abs(math.fsum(losses)), 2)
    return {
        "trades": n,
        "win_rate": round(len(wins) / n, 3),
        "profit_factor": "no losses in sample" if pf is None else pf,
        "expectancy_R": round(total / n, 3),
        "sum_R": round(total, 2),
        "max_drawdown_R": round(max_dd, 2),
    }
