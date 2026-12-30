"""Offline, fixed-window v5 audit. See FINANCE_REVIEW.md for assumptions."""
import csv
import statistics as stats
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

DATA = Path(__file__).resolve().parents[1] / "docs" / "data"
START, END = "2026-10-30", "2026-12-28"
NY = ZoneInfo("America/New_York")


def rows(filename, key="sp500_date"):
    with (DATA / filename).open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if START <= r[key] <= END]


def independent(row):
    """Explicit v5 spec, deliberately independent of the product code."""
    dd, cape, fear, baa, philly, vix = (float(row[k]) for k in (
        "drawdown_pct", "cape_percentile", "fear_greed", "credit_spread_percentile", "ism", "vix"))
    tech = 30
    knots = [(0, 0), (5, 2), (10, 5), (15, 8), (20, 12), (30, 20), (40, 30)]
    for (lo, a), (hi, b) in zip(knots, knots[1:]):
        if lo <= dd <= hi:
            tech = a + (dd - lo) * (b - a) / (hi - lo)
            break
    total = (tech + (100 - cape) / 5 + min(20, (100 - fear) / 4)
             + baa / 10 + max(0, min(10, 5 - .4 * philly))) * 100 / 90
    pct = 50 * sum(total > b for b in (20, 40, 60, 80))
    pct += 100 if dd >= 30 else 50 if dd >= 20 else 20 if dd >= 10 else 0
    warnings = [s for fired, s in [
        (cape >= 90, "CAPE 역사 고평가권"), (vix >= 28, "VIX 과열"),
        (fear >= 80, "Extreme Greed 국면"), (baa >= 90, "신용 스프레드 역사적 확대")
    ] if fired]
    return round(total, 1), pct, ";".join(warnings)


def require(condition, location):
    if not condition:
        raise ValueError(f"Evidence mismatch at {location}")


def close_time(day):
    hour = 13 if day in ("2026-11-27", "2026-12-24") else 16
    return datetime.combine(date.fromisoformat(day), time(hour), NY)


def sample():
    history = rows("history_oos.csv")
    runs = [r for r in rows("history_oos_runs.csv") if r["status"] == "recorded"]
    flags = rows("history_reduction_signals.csv", "market_date")
    days = [date.fromisoformat(START) + timedelta(days=i) for i in range(60)]
    expected = [str(d) for d in days if d.weekday() < 5 and str(d) not in ("2026-11-26", "2026-12-25")]
    require([r["sp500_date"] for r in history] == expected, "session coverage")
    trades = []
    for i, (r, run, f) in enumerate(zip(history, runs, flags, strict=True)):
        day = r["sp500_date"]
        require(r["rules_version"] == f["rules_version"] == "v5-baa-credit-2026-10-31"
                and f["market_date"] == day and all(run[k] == v for k, v in r.items()), day)
        require(independent(r) == (float(r["total_score"]), float(r["buy_pct"]), r["risk_warnings"]), day)
        require(all(float(f[a]) == float(r[b]) for a, b in [
            ("R1_cape_pct", "cape_percentile"), ("R2_close", "sp500_close"),
            ("R2_drawdown_pct", "drawdown_pct"), ("R3_credit_pct", "credit_spread_percentile")]), day)
        signals = (float(r["cape_percentile"]) >= 90,
                   float(r["sp500_close"]) < float(f["R2_sma200"]) and float(r["drawdown_pct"]) >= 10,
                   float(r["credit_spread_percentile"]) >= 90)
        require(signals == tuple(int(f[k]) for k in ("R1_on", "R2_on", "R3_on")), day)
        generated = datetime.fromisoformat(run["run_utc"])
        require(generated >= close_time(day), day)
        if day < "2026-11-06" or day == END:
            continue
        nxt = history[i + 1]
        execution = nxt["sp500_date"]
        pct = float(r["buy_pct"])
        require(0 <= pct <= 100, day)
        if generated > close_time(execution) - timedelta(hours=1):
            print("Late signal", day, run["run_utc"], "skip", execution)
            pct = 0
        trades.append((execution, float(nxt["sp500_close"]), pct))
    print("v5 sessions checked", len(history))
    for k in ("fear_greed", "vix", "credit_spread_percentile"):
        print("rank correlation vs drawdown", k, round(stats.correlation(
            [float(r["drawdown_pct"]) for r in history], [float(r[k]) for r in history],
            method="ranked"), 3))
    return trades


def replay(trades, mode, fee, target=.5):
    average = stats.mean(x[2] for x in trades)
    shares = cash = turnover = fees = previous = 0
    nav = peak = 1
    mdd = 0
    weights, values = [], []
    for day, price, pct in trades:
        equity = shares * price
        before = equity + cash
        if previous:
            nav *= before / previous
        capital = before + 100
        if mode == "fixed":
            # Exact post-fee equity weight, including any sale.
            gap = capital * target - equity
            order = gap / (1 + (fee if gap >= 0 else -fee) * target)
        else:
            budget = {"DCA": 100, "v5": pct, "matched": average}[mode]
            order = budget / (1 + fee)
        cost = abs(order) * fee
        cash += 100 - order - cost
        shares += order / price
        previous = cash + shares * price
        require(cash >= -1e-8 and shares >= 0, day)
        nav *= previous / capital
        peak = max(peak, nav)
        mdd = min(mdd, nav / peak - 1)
        turnover += abs(order)
        fees += cost
        weights.append(shares * price / previous)
        values.append(previous)
    return (100 * (nav - 1), 100 * mdd, 100 * stats.mean(weights),
            100 * turnover / stats.mean(values), fees, previous)


if __name__ == "__main__":
    series = sample()
    print("start, n, bp, strategy, TWR%, MDD%, stock%, turnover%, fees, wealth")
    for start in ("2026-11-09", "2026-12-01"):
        subset = [r for r in series if r[0] >= start]
        for bp in (10, 0):
            for name in ("DCA", "fixed", "v5", "matched"):
                print(start, len(subset), bp, name, *(round(v, 4) for v in replay(subset, name, bp / 10000)))
            # Additional ex-post diagnostic. A non-tradable target, known only at the end.
            cost = bp / 10000
            target = replay(subset, "v5", cost)[2] / 100
            control = replay(subset, "fixed", cost, target)
            print(start, len(subset), bp, "same_exposure", *(round(v, 4) for v in control))
