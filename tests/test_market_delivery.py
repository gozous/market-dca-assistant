import ast
import csv
import json
from datetime import date, datetime
from pathlib import Path
import subprocess
import tempfile
import unittest

from score_engine import compute_score
from scripts import market_clock as clock
from scripts import verify_pages as pages
from scripts.validate_data_artifact import check_run_append


ROOT = Path(__file__).resolve().parents[1]
NOW = datetime.fromisoformat("2026-12-19T00:49:30+00:00")


def with_evidence(p):
    i = p["inputs"]
    dd, cape, credit = i["drawdown_pct"], i["cape_percentile"], i["credit_spread_percentile"]
    close = 100 - dd
    p["price_snapshot"].update(sp500_close=close, sp500_series=[100] * 9 + [close])
    p["price_crosscheck"] = dict(checked=9, window=10, tolerance=0.002, last_checked_date="2026-12-17",
                                 worst_date="2026-12-10", worst_yahoo=100, worst_fred=100, worst_diff_pct=0)
    p["input_details"] = dict(drawdown_pct=dict(close=close, high=100, window=252, date="2026-12-18"))
    p["reduction_signals"] = dict(
        thresholds=dict(sma_days=200, drawdown_pct=10, cape_percentile=90, credit_percentile=90),
        validated_cut_pp=20, R1=dict(on=cape >= 90, value=cape, validated=False),
        R2=dict(on=dd >= 10, high=100, close=close, sma200=100-dd/200, drawdown_pct=dd, validated=True),
        R3=dict(on=credit >= 90, value=credit, validated=True))
    return p


def payload():
    inputs = dict(drawdown_pct=5, cape_percentile=85, fear_greed=40,
                  credit_spread_percentile=12, ism=2, vix=17, hy_3y_percentile=33)
    quality = dict.fromkeys(inputs, "live")
    quality["hy_3y_percentile"] = "reference_only"
    return with_evidence(dict(generated_at_utc="2026-12-19T00:49:22+00:00", score_status="complete",
                inputs=inputs, data_quality=quality, missing_items=[], result=compute_score(inputs).to_dict(),
                price_snapshot=dict(sp500_date="2026-12-18", nasdaq100_date="2026-12-18",
                                    nasdaq100_close=27826)))


class Sessions(unittest.TestCase):
    def test_boundaries(self):
        for utc, day in [
            ("2026-12-18T20:59", "2026-12-17"), ("2026-12-18T21:00", "2026-12-18"),
            ("2026-12-21T13:00", "2026-12-18"), ("2026-12-24T17:59", "2026-12-23"),
            ("2026-12-24T18:00", "2026-12-24"), ("2026-12-25T22:00", "2026-12-24"),
            ("2027-01-01T23:00", "2026-12-31"), ("2027-03-15T19:59", "2027-03-12"),
            ("2027-03-15T20:00", "2027-03-15"), ("2027-03-26T20:10", "2027-03-25"),
            ("2027-12-31T21:00", "2027-12-31"), ("2028-07-03T17:00", "2028-07-03"),
        ]:
            with self.subTest(utc=utc):
                close = clock.latest_close(datetime.fromisoformat(utc + "+00:00"))
                self.assertEqual(str(close.date()), day)

    def test_unknown_calendar_stops(self):
        with self.assertRaises(ValueError):
            clock.latest_close(datetime.fromisoformat("2029-01-03T00:00+00:00"))

    def test_duplicate_schedule_only_verifies(self):
        self.assertEqual(clock.plan(NOW, payload(), True), ("verify", 199))
        self.assertEqual(clock.plan(NOW, payload(), False)[0], "compute")
        self.assertEqual(clock.plan(NOW.replace(day=22), payload(), True)[0], "compute")

    def test_stale_partial_future_inconsistent(self):
        for field, value in [
            ("sp500_date", "2026-12-17"), ("nasdaq100_date", "2026-12-21"),
            ("nasdaq100_close", None), ("sp500_close", float("nan")),
            ("score_status", "incomplete"), ("missing_items", ["ism"]),
            ("inputs", {}), ("result", None), ("generated_at_utc", "2026-12-18T20:59:59Z"),
            ("generated_at_utc", "2026-12-19T00:50:00Z"),
            ("generated_at_utc", "2026-12-19T00:49:22"),
        ]:
            with self.subTest(field=field):
                p = payload()
                (p if field in p else p["price_snapshot"])[field] = value
                self.assertTrue(clock.snapshot_issue(p, NOW))

    def test_review_notice(self):
        self.assertFalse(clock.credential_notice(date(2026, 12, 19), ""))
        self.assertTrue(clock.credential_notice(date(2027, 2, 15), ""))
        self.assertTrue(clock.credential_notice(date(2026, 12, 19), "2027-01-02"))
        self.assertFalse(clock.credential_notice(date(2026, 12, 19), "2027-01-03"))

    def test_frontend_clock(self):
        html = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        js = html[html.index("const NYSE_HOLIDAYS"):html.index("// End US cash sessions")]
        self.assertIn(json.dumps(clock.HOLIDAYS), js)
        self.assertIn(json.dumps(clock.EARLY), js)
        # Run only the small pure date functions, without loading any dashboard resources.
        script = js + "\nconst p=" + json.dumps(payload()) + """
        const assert = require('node:assert/strict');
        const at = iso => deliveryStatus(p, new Date(iso));
        assert.equal(at('2026-12-19T01:00Z'), '');
        assert.equal(at('2026-12-21T20:59Z'), '');
        assert.match(at('2026-12-21T21:02Z'), /수집 대기/);
        assert.match(at('2026-12-21T21:30Z'), /갱신 지연/);
        assert.match(at('2029-01-03T00:00Z'), /확인 불가/);
        assert.equal(latestSession(new Date('2026-12-25T22:00Z')).day, '2026-12-24');
        assert.equal(latestSession(new Date('2028-07-03T17:00Z')).day, '2028-07-03');
        p.missing_items=['ism'];
        assert.match(at('2026-12-19T01:00Z'), /불완전/);
        """
        subprocess.run(["node", "-e", script], check=True)


class Delivery(unittest.TestCase):
    def test_failed_run_columns_match_current_history(self):
        # Do not import provider dependencies in the isolated validation job.
        tree = ast.parse((ROOT / "scripts/compute_daily.py").read_text(encoding="utf-8"))
        keys = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                    and getattr(n.targets[0], "id", "") == "INPUT_KEYS")
        with (ROOT / "docs/data/history_oos_runs.csv").open(encoding="utf-8") as f:
            header = next(csv.reader(f))
        self.assertEqual(header[8:-3], [*keys, *["dq_" + k for k in keys]])

    def test_require_append_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, new = Path(tmp), Path(tmp) / "incoming"
            new.mkdir()
            name = "history_oos_runs.csv"
            (old / name).write_text("time,status\n1,recorded\n")
            (new / name).write_text("time,status\n1,recorded\n2,failed\n")
            check_run_append(old, new)
            for incoming in ["1,recorded", "2,failed", "1,changed\n2,failed", "1,recorded\n2,failed\n3,failed"]:
                (new / name).write_text("time,status\n" + incoming + "\n")
                with self.assertRaises(ValueError):
                    check_run_append(old, new)

    def test_live_byte_equality_and_target(self):
        files = {name: name.encode() for name in pages.FILES}
        calls = []
        def read(url, size):
            calls.append(url)
            return files[url.split("/", 4)[-1] or "index.html"]
        pages.verify_live(files, pages.TARGETS[0], read)
        self.assertEqual(len(set(calls)), 7)
        with self.assertRaises(ValueError):
            pages.verify_live(files, "gozous/unapproved", read)
        with self.assertRaisesRegex(ValueError, "latest.json"):
            pages.verify_live(files, pages.TARGETS[0],
                              lambda u, n: b"old" if u.endswith("latest.json") else read(u, n))

    def test_native_pages_can_lag_successful_staging(self):
        stage, live = pages.TARGETS
        self.assertEqual(pages.live_targets(stage, live, False), (stage,))
        self.assertEqual(pages.live_targets(stage, "other/source", True), (stage,))
        self.assertEqual(pages.live_targets(live, "other/source", True), (live,))
        targets = pages.live_targets(stage, live, True)
        self.assertEqual(targets, (stage, live))
        files = {name: name.encode() for name in pages.FILES}
        for stale in pages.FILES:
            def read(url, size):
                name = url.split("/", 4)[-1] or "index.html"
                return b"old" if "/market-dca-assistant/" in url and name == stale else files[name]
            with self.subTest(stale=stale):
                pages.verify_live(files, stage, read)
                with self.assertRaisesRegex(ValueError, "live mismatch"):
                    pages.verify_live(files, live, read)

    def test_exact_remote_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "site"
            site.mkdir()
            def git(*args):
                subprocess.run(["git", "-C", str(site), *args], check=True, capture_output=True)
            git("init", "-b", "main")
            git("init", "--bare", str(root / "remote"))
            git("remote", "add", "origin", str(root / "remote"))
            files = {name: name.encode() for name in pages.FILES}
            (site / "data").mkdir()
            (site / ".nojekyll").touch()
            for name, body in files.items():
                (site / name).write_bytes(body)
            git("add", ".")
            git("-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-m", "fixture")
            with self.assertRaises(subprocess.CalledProcessError):
                pages.verify_tree(files, site)
            git("push", "origin", "main")
            pages.verify_tree(files, site)
            with self.assertRaisesRegex(ValueError, "mismatch"):
                pages.verify_tree({**files, "index.html": b"changed"}, site)


class CommitBoundary(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.old, self.new = Path(folder.name), Path(folder.name) / "new"
        self.new.mkdir()
        self.runs = "history_oos_runs.csv"
        self.official = "history_oos.csv"
        self.head = "run_utc,date_utc,sp500_date,status,note\n"
        self.before = "date_utc,sp500_date\n2026-12-18,2026-12-17\n"
        self.added = "2026-12-19,2026-12-18\n"
        (self.old / self.runs).write_text(self.head)
        (self.old / self.official).write_text(self.before)
        (self.new / self.official).write_text(self.before + self.added)
        (self.new / "latest.json").write_text(json.dumps(payload()))

    def run_row(self, status):
        (self.new / self.runs).write_text(
            self.head + f"2026-12-19T00:49:22+00:00,2026-12-19,2026-12-18,{status},\n")

    def test_late_failure_records_diagnostic_only(self):
        for status in ("recorded", "kept_existing"):
            self.run_row(status)
            check_run_append(self.old, self.new, "failure")
            with (self.new / self.runs).open() as f:
                row = list(csv.DictReader(f))[0]
            self.assertEqual(row["status"], "failed")
            self.assertEqual(row["sp500_date"], "")
            self.assertTrue(row["note"])

    def test_failure_cannot_be_published_as_success(self):
        self.run_row("failed")
        with self.assertRaises(ValueError):
            check_run_append(self.old, self.new, "success")

    def test_official_history_must_match_the_run(self):
        self.run_row("recorded")
        check_run_append(self.old, self.new, "success")
        for change in (self.before, self.before + self.added * 2, self.before.replace("17", "16") + self.added):
            (self.new / self.official).write_text(change)
            with self.assertRaises(ValueError):
                check_run_append(self.old, self.new, "success")

    def test_reject_inconsistent_attempt_before_commit(self):
        self.run_row("recorded")
        for key in ("reduction_signals", "price_crosscheck"):
            p = payload()
            p.pop(key)
            (self.new / "latest.json").write_text(json.dumps(p))
            with self.assertRaises(ValueError):
                check_run_append(self.old, self.new, "success")

    def test_same_session_retry_preserves_history(self):
        self.run_row("kept_existing")
        with self.assertRaises(ValueError):
            check_run_append(self.old, self.new, "success")
        (self.old / self.official).write_text(self.before + self.added)
        check_run_append(self.old, self.new, "success")


class ScoreIntegrity(unittest.TestCase):
    def test_recomputed_buy_ranges(self):
        for dd, pct in [(0, 100), (10, 120), (20, 200), (30, 250), (40, 300)]:
            with self.subTest(dd=dd):
                p = payload()
                p["inputs"].update(drawdown_pct=dd, cape_percentile=30, fear_greed=10,
                                   credit_spread_percentile=75, ism=-5)
                p["result"] = compute_score(p["inputs"]).to_dict()
                with_evidence(p)
                self.assertEqual(p["result"]["buy_pct"], pct)
                self.assertEqual(clock.snapshot_issue(p, NOW), "")
                self.assertEqual(clock.plan(NOW, p, True)[0], "verify")

    def test_partial_coverage_is_valid(self):
        for count, last in ((3, "2026-12-10"), (9, "2026-12-17"), (10, "2026-12-18")):
            p = payload()
            p["price_crosscheck"].update(checked=count, last_checked_date=last)
            if count == 3:
                p["price_crosscheck"]["checked_dates"] = ["2026-12-07","2026-12-09","2026-12-10"]
            self.assertEqual(clock.snapshot_issue(p, NOW), "")

    def test_invalid_values_and_tampering(self):
        for key, bad in [("total_score", 78.1), ("total_score", 101), ("buy_pct", 0),
                         ("buy_pct", 301), ("buy_pct", True), ("buy_pct", float("nan")),
                         ("risk_warnings", ["incorrect"])]:
            p = payload()
            p["result"][key] = bad
            self.assertTrue(clock.snapshot_issue(p, NOW), key)
        for key in ("drawdown_pct", "cape_percentile", "fear_greed", "credit_spread_percentile"):
            p = payload()
            p["inputs"][key] = 141
            p["result"] = compute_score(p["inputs"]).to_dict()
            self.assertIn("out of range", clock.snapshot_issue(p, NOW))

    def test_missing_only_with_marker(self):
        for key, marker in (("hy_3y_percentile", "reference_unavailable"), ("vix", "unavailable")):
            p = payload()
            p["inputs"][key] = None
            self.assertTrue(clock.snapshot_issue(p, NOW))
            p["data_quality"][key] = marker
            self.assertEqual(clock.snapshot_issue(p, NOW), "")
            p["inputs"]["fear_greed"] = None
            self.assertTrue(clock.snapshot_issue(p, NOW))

    def test_source_and_history_agree(self):
        from scripts.check_snapshot import check_history
        data = ROOT / "docs/data"
        p = json.loads((data / "latest.json").read_bytes())
        self.assertEqual(clock.score_issue(p), "")
        check_history(data, p)
        p["result"]["total_score"] += 1
        with self.assertRaisesRegex(ValueError, "total_score"):
            check_history(data, p)

    def test_current_history_replays(self):
        with (ROOT / "docs/data/history_oos.csv").open(encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                with self.subTest(day=row["sp500_date"]):
                    keys = ("drawdown_pct", "cape_percentile", "fear_greed",
                            "credit_spread_percentile", "ism", "vix")
                    inputs = {k: float(row[k]) if row[k] else None for k in keys}
                    result = compute_score(inputs).to_dict()
                    for key in ("total_score", "buy_pct"):
                        self.assertEqual(result[key], float(row[key]))
                    self.assertEqual(";".join(result["risk_warnings"]), row["risk_warnings"])

    def test_optional_columns_preserve_required_history_checks(self):
        from scripts.validate_publication import validate_official
        with (ROOT / "docs/data/history_oos.csv").open(encoding="utf-8-sig") as f:
            original = list(csv.DictReader(f))[-1]
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "history_oos.csv"
            def write(row):
                with file.open("w", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=original.keys())
                    writer.writeheader()
                    writer.writerow(row)
            for key, marker in (("vix", "unavailable"), ("hy_3y_percentile", "reference_unavailable")):
                row = {**original, key: "", "dq_" + key: marker}
                write(row)
                validate_official(file)
                for change in [{"dq_" + key: "live"}, {key: "10"}, {"fear_greed": ""}]:
                    write({**row, **change})
                    with self.assertRaises(ValueError):
                        validate_official(file)

    def test_dashboard_thresholds_and_expiration(self):
        html = (ROOT / "docs/index.html").read_text(encoding="utf-8")
        def part(start, end):
            i = html.index(start)
            return html[i:html.index(end, i)]
        js = "\n".join([
            part("function techScore", "function getCss"), part("const TH =", "function macroItemText"),
            part("const SCORE_INPUT_KEYS", "function dqState"),
            part("const NYSE_HOLIDAYS", "function renderDataBanner"),
            part("function localCompute", "function applyResult"),
        ])
        js += "\nconst p=" + json.dumps(payload()) + """
        const assert = require("node:assert/strict");
        for (const [v, name] of [[24,'극단적 공포'], [25,'공포'], [40.43,'공포'], [44.5,'중립'],
            [55,'중립'], [56,'탐욕'], [75,'탐욕'], [76,'극단적 탐욕'], [79.9,'극단적 탐욕'], [80,'극단적 탐욕']]) {
            const r = localCompute({...p.inputs, fear_greed:v});
            assert.equal(fgBand(v),name);
            assert.ok(judgeFg(v,30).read.includes(name));
            assert.ok(r.sub_scores.fear_greed.reason.includes("'"+name+"'"));
            assert.equal(r.risk_warnings.includes('Extreme Greed 국면'),v >= 80);
        }
        assert.match(crosscheckLabel({...p,price_crosscheck:null}),/확인 불가/);
        p.rules_version = 'v5-baa-credit-2026-10-31';
        p.price_snapshot.macro = {vix:{value:p.inputs.vix,date:p.price_snapshot.sp500_date}};
        assert.equal(evidenceHold(p), '');
        for (const change of [
            q => q.result.total_score++,
            q => q.result.buy_pct++,
            q => q.result.risk_warnings.push('VIX 과열'),
            q => q.result.sub_scores.technical.raw_value++,
            q => q.price_snapshot.macro.vix.value++,
            q => q.rules_version = 'unknown'
        ]) {
            const broken = JSON.parse(JSON.stringify(p));
            change(broken);
            assert.match(evidenceHold(broken), /보류/);
        }
        for(const [y, ok] of [[100.2,true],[99.8,true],[100.200001,false],[99.799999,false]]) {
            const sample = JSON.parse(JSON.stringify(p));
            sample.price_snapshot.sp500_series[3] = y;
            Object.assign(sample.price_crosscheck,{worst_yahoo:y,worst_diff_pct:0.2});
            assert.equal(validPriceCheck(sample),ok);
        }
        for(const [close,dd] of [[90,10],[80,20],[70,30],[90.00001,9.99999]]) {
            const sample = JSON.parse(JSON.stringify(p));
            sample.price_snapshot.sp500_close = sample.input_details.drawdown_pct.close = close;
            sample.price_snapshot.sp500_series[9] = close;
            sample.reduction_signals.R2.sma200 = 100-dd/200;
            sample.inputs.drawdown_pct = dd;
            Object.assign(sample.reduction_signals.R2,{close,drawdown_pct:dd,on:dd>=10});
            assert.equal(validSignals(sample),true);
            if (close === 90) {
                sample.inputs.drawdown_pct = sample.reduction_signals.R2.drawdown_pct = 9.999999999999998;
                sample.reduction_signals.R2.on = false;
                assert.equal(validSignals(sample),false);
            }
        }
        for (const key of ['R1','R2','R3']) {
            const broken = JSON.parse(JSON.stringify(p));
            broken.reduction_signals[key].on = true;
            assert.match(evidenceHold(broken), /보류/);
        }
        for (const checked of [0,2,3,9,10,11]) {
            const sample = {...p, price_crosscheck:{...p.price_crosscheck,checked}};
            if (checked === 3) sample.price_crosscheck.checked_dates = ['2026-12-07','2026-12-10','2026-12-17'];
            assert.equal(validPriceCheck(sample), checked === 3 || checked === 9);
        }
        for (const [dd, pct] of [[10,120],[20,150]]) {
            assert.equal(localCompute({...p.inputs,drawdown_pct:dd,cape_percentile:50,fear_greed:50,
                credit_spread_percentile:50,ism:0}).buy_pct,pct);
        }
        assert.match(crosscheckLabel(p),/2026-12-17까지.*대기/);
        p.price_crosscheck.last_checked_date='2026-12-18';
        assert.match(crosscheckLabel(p),/확인 불가/);
        p.price_crosscheck.checked=10;
        assert.match(crosscheckLabel(p),/2026-12-18 완료/);
        for (const change of [
            v => v.price_snapshot.sp500_series[6] = -100,
            v => v.price_snapshot.sp500_series[6] = 101,
            v => v.reduction_signals.R2.sma200 = 1,
            v => v.price_crosscheck.checked_dates = []
        ]) {
            const broken = JSON.parse(JSON.stringify(p));
            change(broken);
            assert.match(evidenceHold(broken), /보류/);
        }
        """
        subprocess.run(["node", "-e", js], check=True)
