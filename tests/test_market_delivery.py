import ast
import csv
import json
from datetime import date, datetime
from pathlib import Path
import subprocess
import tempfile
import unittest

from scripts import market_clock as clock
from scripts import verify_pages as pages
from scripts.validate_data_artifact import check_run_append


ROOT = Path(__file__).resolve().parents[1]
NOW = datetime.fromisoformat("2026-12-19T00:49:30+00:00")


def payload():
    return dict(generated_at_utc="2026-12-19T00:49:22+00:00", score_status="complete",
                inputs=dict(drawdown_pct=5, cape_percentile=85, fear_greed=40,
                            credit_spread_percentile=12, ism=2),
                missing_items=[], result=dict(total_score=28.1, buy_pct=50),
                price_snapshot=dict(sp500_date="2026-12-18", nasdaq100_date="2026-12-18",
                                    sp500_close=7301, nasdaq100_close=27826))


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

    def test_same_session_retry_preserves_history(self):
        self.run_row("kept_existing")
        with self.assertRaises(ValueError):
            check_run_append(self.old, self.new, "success")
        (self.old / self.official).write_text(self.before + self.added)
        check_run_append(self.old, self.new, "success")
