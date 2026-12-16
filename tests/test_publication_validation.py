import csv, json, tempfile, unittest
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
        self.headers = ["date_utc","rules_version","sp500_date","sp500_close","nasdaq100_close","total_score","buy_pct","drawdown_pct","cape_percentile","fear_greed","credit_spread_percentile","hy_3y_percentile","ism","vix","dq_drawdown_pct","dq_cape_percentile","dq_fear_greed","dq_credit_spread_percentile","dq_hy_3y_percentile","dq_ism","dq_net_flow_index","dq_vix"]
        self.row = dict(zip(self.headers, ["2026-12-15","v1","2026-12-14","100","200","50","25","2","50","50","50","50","50","20","live","live","live","live","live","live","excluded_from_scoring","live"]))
        self.valid()
    def tearDown(self): self.tmp.cleanup()
    def valid(self):
        write_csv(self.data/"history_oos.csv", self.headers, [self.row.copy()])
        write_csv(self.data/"history_oos_runs.csv", ["run_utc","date_utc","sp500_date","status"], [{"run_utc":"2026-12-15T22:00:00+00:00","date_utc":"2026-12-15","sp500_date":"2026-12-14","status":"recorded"}])
        (self.data/"latest.json").write_text(json.dumps({"generated_at_utc":"2026-12-15T22:00:00+00:00","price_snapshot":{"sp500_date":"2026-12-14"}}))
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
        path = self.data / "history_reduction_signals.csv"
        path.write_text(
            "market_date,rules_version,R1_on,R1_cape_pct,R2_on,R2_close,R2_sma200,R2_drawdown_pct,R3_on,R3_credit_pct\n"
            "2026-12-14,v1,1,80,0,100,90,10,1,75\n",
            encoding="utf-8",
        )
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
