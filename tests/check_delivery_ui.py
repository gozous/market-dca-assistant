"""Exercise the dashboard status in headless Chrome on a read-only CI runner."""
import json
from pathlib import Path
import re
import subprocess
import tempfile


def main():
    html = Path("docs/index.html").read_text(encoding="utf-8")
    html = re.sub("<link [^>]*>", "", html)
    payload = json.loads(Path("docs/data/latest.json").read_bytes())
    snapshot = payload["price_snapshot"]
    snapshot.update(sp500_date="2026-12-18", nasdaq100_date="2026-12-18")
    payload["generated_at_utc"] = "2026-12-19T00:49:22Z"
    payload["price_crosscheck"] = {"checked": 9, "last_checked_date": "2026-12-17"}
    payload["reduction_signals"]["R2"].update(on=False, close=7301, high=7819, sma200=7379, drawdown_pct=6.62)
    # No network requests and no production DOM modifications.
    for stamp, expected in [
        ("2026-12-19T00:54Z", "2026-12-18(시장일)"),
        ("2026-12-21T21:02Z", "수집 대기"),
        ("2026-12-21T21:31Z", "갱신 지연"),
        ("2026-12-28T00:00Z", "갱신 지연"),
        (None, "데이터 조회 실패"),
    ]:
        fixture = json.dumps(payload if stamp else None).replace("<", r"\u003c")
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
                "google-chrome", "--headless", "--disable-background-networking",
                "--user-data-dir=" + tmp + "/profile", "--virtual-time-budget=2000",
                "--dump-dom", sample.as_uri()
            ], text=True, timeout=30)
            label = re.search(r'<span id="conn-label">(.*?)</span>', output, re.S)
            if not label or expected not in label[1]:
                raise AssertionError(f"Expected dashboard status {expected}")
            if stamp and "00:54" in stamp and "갱신 지연" in label[1]:
                raise AssertionError("False delay")
            def contents(tag, name):
                match = re.search(fr'<{tag} [^>]*id="{name}"[^>]*>(.*)', output, re.S)
                if not match:
                    raise AssertionError(name)
                return match[1].split("</" + tag + ">", 1)[0]
            if stamp:
                if "2026-12-17까지" not in output or "최신 종가 대조 대기" not in output:
                    raise AssertionError("Cross-check date missing")
                if "00:54" in stamp:
                    if "지금 할 일" not in contents("div", "sum-body") and "지금 할 일" not in output.split("<script>")[0]:
                        raise AssertionError("No summary on valid snapshot")
                else:
                    for name in ("sum-body", "plan-body", "mkt-body", "reduce-intro", "macro-strategy"):
                        if "판단을 보류" not in contents("div", name):
                            raise AssertionError(f"Stale guidance in {name}")
            print("PASS", stamp, expected)


if __name__ == "__main__":
    main()
