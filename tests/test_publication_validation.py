import csv, json, shutil, tempfile, unittest
from datetime import datetime, timedelta
from pathlib import Path
from scripts.validate_publication import validate_snapshot


def fake_fred_key():
    # FRED v1 keys are 32-character lowercase alphanumeric, not limited to hexadecimal.
    return "abcdefghijklmnop" + "qrstuvwxyz123456"

def write_csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)

class PublicationValidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = Path(self.tmp.name) / "data"
        self.data.mkdir()
        self.source = Path(__file__).resolve().parents[1] / "docs/data"
        self.valid()
        with (self.data / "history_oos.csv").open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            self.headers, self.row = reader.fieldnames, next(reader)
    def tearDown(self): self.tmp.cleanup()
    def valid(self):
        for name in ("history_oos.csv", "history_oos_runs.csv", "latest.json"):
            shutil.copyfile(self.source / name, self.data / name)
    def test_valid_snapshot(self): validate_snapshot(self.data)
    def test_duplicate_market_date(self):
        write_csv(self.data/"history_oos.csv", self.headers, [self.row,self.row])
        with self.assertRaisesRegex(ValueError,"duplicate market date"): validate_snapshot(self.data)
    def test_future_market_date(self):
        row=self.row.copy(); row["sp500_date"]="2099-01-01"
        write_csv(self.data/"history_oos.csv",self.headers,[row])
        with self.assertRaisesRegex(ValueError,"later than record date"): validate_snapshot(self.data)
    def test_missing_required_value(self):
        row=self.row.copy(); row["cape_percentile"]=""
        write_csv(self.data/"history_oos.csv",self.headers,[row])
        with self.assertRaisesRegex(ValueError,"empty required field"): validate_snapshot(self.data)
    def test_nonnumeric_score(self):
        row=self.row.copy(); row["total_score"]="not-a-number"
        write_csv(self.data/"history_oos.csv",self.headers,[row])
        with self.assertRaisesRegex(ValueError,"nonnumeric total_score"): validate_snapshot(self.data)
    def test_reduction_signal_history_validation(self):
        name = "history_reduction_signals.csv"
        shutil.copyfile(self.source / name, self.data / name)
        validate_snapshot(self.data)

    def test_truncated_file_is_rejected_then_original_recovers(self):
        for name in ("history_oos.csv", "history_oos_runs.csv", "history_reduction_signals.csv"):
            with self.subTest(name=name):
                path = self.data / name
                lines = (self.source / name).read_text().splitlines(keepends=True)
                # Remove the most recent successful attempt, even if failures follow it.
                if name == "history_oos_runs.csv":
                    payload = json.loads((self.data / "latest.json").read_bytes())
                    lines = [line for line in lines if not line.startswith(payload["generated_at_utc"])]
                else:
                    lines.pop()
                path.write_text("".join(lines))
                with self.assertRaises(ValueError):
                    validate_snapshot(self.data)
                shutil.copyfile(self.source / name, path)
                validate_snapshot(self.data)

    def test_rewrite_and_unknown_status_are_rejected(self):
        self.row["total_score"] = "0" if float(self.row["total_score"]) else "1"
        path = self.data / "history_oos.csv"
        with path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        write_csv(path, self.headers, [self.row, *rows[1:]])
        with self.assertRaisesRegex(ValueError, "differs from recorded runs"):
            validate_snapshot(self.data)
        self.valid()
        path = self.data / "history_oos_runs.csv"
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            fields, rows = reader.fieldnames, list(reader)
        rows[-1]["status"] = "unknown"
        write_csv(path, fields, rows)
        with self.assertRaisesRegex(ValueError, "unrecognized run status"):
            validate_snapshot(self.data)

    def test_retry_then_failure_preserves_first_record(self):
        path = self.data / "history_oos_runs.csv"
        latest = self.data / "latest.json"
        payload = json.loads(latest.read_bytes())
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            fields, rows = reader.fieldnames, list(reader)
        retry = next(r.copy() for r in rows if r["run_utc"] == payload["generated_at_utc"])
        retry["status"] = "kept_existing"
        retry["nasdaq100_close"] = str(payload["price_snapshot"]["nasdaq100_close"] + 1)
        for row in (retry, dict(retry, status="failed")):
            stamp = datetime.fromisoformat(rows[-1]["run_utc"]) + timedelta(seconds=1)
            row.update(run_utc=stamp.isoformat(), date_utc=stamp.date().isoformat())
            rows.append(row)
        write_csv(path, fields, rows)
        with self.assertRaisesRegex(ValueError, "latest successful run mismatch"):
            validate_snapshot(self.data)
        payload["generated_at_utc"] = retry["run_utc"]
        latest.write_text(json.dumps(payload))
        with self.assertRaisesRegex(ValueError, "nasdaq100_close"):
            validate_snapshot(self.data)
        payload["price_snapshot"]["nasdaq100_close"] = float(retry["nasdaq100_close"])
        latest.write_text(json.dumps(payload))
        validate_snapshot(self.data)

    def test_duplicate_reduction_signal_market_day_rejected(self):
        path = self.data / "history_reduction_signals.csv"
        header = "market_date,rules_version,R1_on,R1_cape_pct,R2_on,R2_close,R2_sma200,R2_drawdown_pct,R3_on,R3_credit_pct\n"
        row = "2026-12-14,v1,1,80,0,100,90,10,1,75\n"
        path.write_text(header + row + row, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate market_date"):
            validate_snapshot(self.data)

    def test_quoted_json_api_key(self):
        (self.data/"latest.json").write_text(json.dumps({"generated_at_utc":"2026-12-15T22:00:00+00:00","price_snapshot":{"sp500_date":"2026-12-14"},"FRED_API_KEY":fake_fred_key()}))
        with self.assertRaisesRegex(ValueError,"possible API key"): validate_snapshot(self.data)
    def test_api_key_in_public_html_rejected(self):
        (self.data.parent/"index.html").write_text('"FRED_API_KEY": "' + fake_fred_key() + '"')
        with self.assertRaisesRegex(ValueError,"possible API key assignment"): validate_snapshot(self.data)
    def test_quoted_text_api_key(self):
        (self.data/"extra.txt").write_text('"api_key": "' + fake_fred_key() + '"')
        with self.assertRaisesRegex(ValueError,"possible API key assignment"): validate_snapshot(self.data)

if __name__ == "__main__": unittest.main()
