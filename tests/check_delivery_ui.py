"""Exercise the dashboard status in headless Chrome on a read-only CI runner."""
import json
from html.parser import HTMLParser
import shutil
import sys
from pathlib import Path
import re
import subprocess
import tempfile


class DashboardText(HTMLParser):
    """Collect nested div/span text, including terms wrapped by the glossary."""
    def __init__(self):
        super().__init__()
        self.stack = []
        self.text = {}

    def handle_starttag(self, tag, attrs):
        if tag in {"div", "span"}:
            self.stack.append(dict(attrs).get("id"))

    def handle_endtag(self, tag):
        if tag in {"div", "span"} and self.stack:
            self.stack.pop()

    def handle_data(self, data):
        for name in self.stack:
            if name:
                self.text[name] = self.text.get(name, "") + data


def main():
    html = Path("docs/index.html").read_text(encoding="utf-8")
    html = re.sub("<link [^>]*>", "", html)
    payload = json.loads(Path("docs/data/latest.json").read_bytes())
    snapshot = payload["price_snapshot"]
    # Pin a consistent fixture independent of the changing market data in main.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from test_market_delivery import payload as fixture_payload
    fixed = fixture_payload()
    snapshot.update(fixed.pop("price_snapshot"))
    payload.update(fixed)
    snapshot["macro"] = {"vix": {"value": fixed["inputs"]["vix"], "date": snapshot["sp500_date"]}}
    snapshot["nasdaq100_drawdown_pct"] = 11
    payload["rules_version"] = "v5-baa-credit-2026-10-31"
    # No network requests and no production DOM modifications.
    for stamp, expected, fault in [
        ("2026-12-19T00:54Z", "2026-12-18(시장일)", None),
        ("2026-12-19T00:54Z", "추세 신호", "R2"),
        ("2026-12-19T00:54Z", "추세 신호", "sma"),
        ("2026-12-19T00:54Z", "추세 신호", "series"),
        ("2026-12-19T00:54Z", "교차 검증 근거", "date"),
        ("2026-12-19T00:54Z", "교차 검증 근거", "crosscheck"),
        ("2026-12-21T21:02Z", "수집 대기", None),
        ("2026-12-21T21:31Z", "갱신 지연", None),
        ("2026-12-28T00:00Z", "갱신 지연", None),
        (None, "데이터 조회 실패", None),
    ]:
        sample_data = json.loads(json.dumps(payload))
        if fault == "R2":
            sample_data["reduction_signals"]["R2"]["on"] = True
        if fault == "sma":
            sample_data["reduction_signals"]["R2"]["sma200"] = 1
        if fault == "series":
            sample_data["price_snapshot"]["sp500_series"][-4] = -100
        if fault == "date":
            sample_data["price_crosscheck"]["last_checked_date"] = "2026-12-18"
        if fault == "crosscheck":
            sample_data["price_crosscheck"] = None
        fixture = json.dumps(sample_data if stamp else None).replace("<", r"\u003c")
        setup = """
        const fixed = Date.parse('%s');
        window.Date = class extends Date {
            constructor(...args){ super(...(args.length ? args : [fixed])); }
            static now(){return fixed;}
        };
        const fixture = %s;
        window.fetch = async url => ({
            ok: !!fixture && url === './data/latest.json', json: async () => fixture
        });
        """ % (stamp or "2026-12-19T00:54Z", fixture)
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "dashboard.html"
            sample.write_text(html.replace("<script>", "<script>" + setup, 1), encoding="utf-8")
            output = subprocess.check_output([
                shutil.which("google-chrome") or "chromium", "--headless", "--disable-background-networking",
                "--user-data-dir=" + tmp + "/profile", "--virtual-time-budget=2000",
                "--dump-dom", sample.as_uri()
            ], text=True, timeout=30)
            dom = DashboardText()
            dom.feed(output)
            dom.close()
            label = dom.text["conn-label"]
            if expected not in label:
                raise AssertionError(f"Expected {expected}, got {label}")
            if stamp and "00:54" in stamp and "갱신 지연" in label:
                raise AssertionError("False delay")
            if stamp:
                if fault and "산출 불가" not in dom.text["buy-pct"]:
                    raise AssertionError("Unverified allocation")
                version = dom.text["ver-line"]
                if fault in ("crosscheck", "date"):
                    if "교차 검증일 확인 불가" not in version:
                        raise AssertionError("False cross-check claim")
                elif "2026-12-17까지" not in version or "최신 종가 대조 대기" not in version:
                    raise AssertionError("Cross-check date missing")
                if "00:54" in stamp and not fault:
                    if "지금 할 일" not in dom.text["sum-body"]:
                        raise AssertionError("No summary on valid snapshot")
                else:
                    for name in ("sum-body", "plan-body", "mkt-body", "reduce-intro", "macro-strategy"):
                        if "판단을 보류" not in dom.text[name]:
                            raise AssertionError(f"Stale guidance in {name}")
            print("PASS", stamp, expected, fault)


if __name__ == "__main__":
    main()
