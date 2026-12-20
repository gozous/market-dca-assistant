"""Offline acceptance cases for F01-F03, independent of today's source values."""
import io
import json
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import pandas as pd

from backtest.data import load_from_csv
from score_engine import compute_score
from scripts import (buy_signal_validation, data_sources, market_clock, price_crosscheck,
                     reduction_signals, sell_rule_validation)
from scripts.validate_publication import validate_snapshot
from scripts.validate_data_artifact import validate_data_artifact
from scripts.check_snapshot import check_history


DATA = Path(__file__).resolve().parents[1] / "docs/data"


class Thresholds(unittest.TestCase):
    def test_price_to_allocation(self):
        for high in (100, 123.4):
            for edge in (10, 20, 30):
                for delta in (-0.00001, 0, 0.00001):
                    close = round(high * (100 - edge) / 100 + delta, 6)
                    with self.subTest(high=high, edge=edge, delta=delta):
                        series = pd.Series([high] * 251 + [close], index=pd.bdate_range("2025-01-01", periods=252))
                        dd = data_sources.compute_drawdown_pct(series)
                        self.assertEqual(dd >= edge, delta <= 0)
                        if not delta:
                            self.assertEqual(dd, edge)
                        signal = reduction_signals.compute(series, 50, 50)["R2"]
                        self.assertEqual(signal["drawdown_pct"], dd)
                        self.assertIs(signal["on"], edge > 10 or delta <= 0)
                        csv = "date,close,cape_percentile,fear_greed,credit_spread_percentile,ism,net_flow_index,vix\n"
                        csv += f"2026-12-17,{high},50,50,50,0,0,17\n2026-12-18,{close},50,50,50,0,0,17\n"
                        self.assertEqual(load_from_csv(io.StringIO(csv)).drawdown_pct.iloc[-1], dd)
                        inputs = dict(drawdown_pct=dd, cape_percentile=50, fear_greed=50,
                                      credit_spread_percentile=50, ism=0)
                        if high == 100 and not delta and edge in (10, 20):
                            self.assertEqual(compute_score(inputs).buy_pct, {10:120, 20:150}[edge])
                        empty = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
                        rules = sell_rule_validation.build_rules(series, {}, empty)
                        self.assertEqual(rules.R2.iloc[-1], signal["on"])
                        signals = buy_signal_validation.build_signals(series, {}, empty, empty)
                        self.assertEqual(signals.drawdown_pct.iloc[-1], dd)

    def test_generated_snapshot_and_legacy_tier_mismatch(self):
        p = json.loads((DATA / "latest.json").read_bytes())
        p["generated_at_utc"] = "2026-12-19T00:49:22+00:00"
        now = datetime.fromisoformat(p["generated_at_utc"])
        days = pd.bdate_range(end="2026-12-18", periods=252)
        prices = pd.Series([100.] * 251 + [90.], index=days)
        p["price_snapshot"].update(sp500_date="2026-12-18", nasdaq100_date="2026-12-18",
                                   sp500_close=90, sp500_series=prices.tail(60).tolist())
        p["inputs"].update(drawdown_pct=data_sources.compute_drawdown_pct(prices),
                           cape_percentile=90, credit_spread_percentile=90)
        p["input_details"]["drawdown_pct"] = dict(data_sources._DD_LAST)
        p["result"] = compute_score(p["inputs"]).to_dict()
        pairs = [(str(d.date()), v) for d, v in prices.tail(10).items()]
        ok, _, p["price_crosscheck"] = price_crosscheck.compare(pairs, dict(pairs[:3]))
        self.assertTrue(ok)
        p["reduction_signals"] = reduction_signals.compute(prices, 90, 90)
        self.assertTrue(all(p["reduction_signals"][key]["on"] for key in ("R1","R2","R3")))
        self.assertEqual(market_clock.snapshot_issue(p, now), "")
        old = (1 - 90 / 100) * 100
        p["inputs"]["drawdown_pct"] = old
        p["result"] = compute_score(p["inputs"]).to_dict()
        p["reduction_signals"]["R2"].update(drawdown_pct=old, on=False)
        self.assertIn("drawdown", market_clock.snapshot_issue(p, now))

    def test_crosscheck_inclusive_tolerance(self):
        for value, ok in [(100.2, True), (99.8, True), (100.200001, False), (99.799999, False)]:
            y = [(f"2026-12-{n}", value) for n in (16, 17, 18)]
            self.assertEqual(price_crosscheck.compare(y, dict.fromkeys(dict(y), 100))[0], ok)
        self.assertFalse(price_crosscheck.compare(y * 2, dict(y))[0])


class Evidence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name) / "data"
        shutil.copytree(DATA, self.data)

    def verify(self, change):
        p = json.loads((DATA / "latest.json").read_bytes())
        now = datetime.fromisoformat(p["generated_at_utc"])
        self.assertEqual(market_clock.snapshot_issue(p, now), "")
        change(p)
        self.assertTrue(market_clock.snapshot_issue(p, now))
        self.assertEqual(market_clock.plan(now, p, True)[0], "compute")
        (self.data / "latest.json").write_text(json.dumps(p))
        for gate in (validate_snapshot, validate_data_artifact):
            with self.assertRaises(ValueError):
                gate(self.data)
        with self.assertRaises(ValueError):
            check_history(self.data, p)

    def test_inconsistent_signals(self):
        for key in ("R1", "R2", "R3"):
            with self.subTest(key=key):
                def flip(p):
                    r = p["reduction_signals"][key]
                    r["on"] = not r["on"]
                self.verify(flip)
                self.verify(lambda p: p["reduction_signals"].pop(key))
        for name in ("sma200", "high", "close", "drawdown_pct"):
            self.verify(lambda p: p["reduction_signals"]["R2"].pop(name))
        self.verify(lambda p: p["reduction_signals"]["R2"].update(on=1))
        self.verify(lambda p: p["reduction_signals"]["R2"].update(high=1))
        self.verify(lambda p: p["reduction_signals"]["R1"].update(value=101))
        self.verify(lambda p: p["reduction_signals"]["thresholds"].update(sma_days=199))
        self.verify(lambda p: p["input_details"].pop("drawdown_pct"))

    def test_series_and_moving_average(self):
        self.verify(lambda p: p["reduction_signals"]["R2"].update(sma200=1))
        def corrupt(p):
            p["price_snapshot"]["sp500_series"][-4] = -100
        self.verify(corrupt)

    def test_checked_dates_are_ordered_and_bound_to_summary(self):
        dates = ["2026-12-07", "2026-12-10", "2026-12-17"]
        summary = dict(window=10, tolerance=0.002, checked=3, last_checked_date=dates[-1],
                       worst_date=dates[1], worst_yahoo=100, worst_fred=100, worst_diff_pct=0)
        sessions = [str(x.date()) for x in pd.bdate_range("2026-12-07", periods=10)]
        def issue(**edits):
            return price_crosscheck.evidence_issue({**summary, **edits}, sessions, [100]*10)
        self.assertFalse(issue(checked_dates=dates))
        for bad in (None, [], dates[::-1], [dates[1], dates[1], dates[2]]):
            self.assertTrue(issue(checked_dates=bad))
        self.assertTrue(issue(checked_dates=dates, last_checked_date="2026-12-18"))
        self.assertTrue(issue(last_checked_date="2026-12-18"))

    def test_invalid_price_evidence(self):
        self.verify(lambda p: p.update(price_crosscheck=None))
        self.verify(lambda p: p["price_snapshot"].update(sp500_series=[-1] * 10))
        for key, bad in [("checked", 0), ("checked", 2), ("checked", 11), ("checked", True),
                         ("last_checked_date", "2099-12-31"), ("last_checked_date", "2026-02-30"),
                         ("last_checked_date", "2026-12-12"), ("worst_date", "2000-01-01"),
                         ("window", 11), ("tolerance", 0.01), ("worst_diff_pct", 0.21),
                         ("worst_fred", 0), ("worst_yahoo", 1)]:
            with self.subTest(key=key, bad=bad):
                self.verify(lambda p: p["price_crosscheck"].update({key: bad}))
