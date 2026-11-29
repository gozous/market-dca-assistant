"""① 탭 '지금 시장 상황'의 의미 문장이 같은 데이터의 반대 사실과 충돌하지 않는지 확인한다.
브라우저(Playwright)가 없으면 건너뛴다. 실제 docs/index.html의 marketRead()를 그대로 호출한다."""
import copy, functools, http.server, json, socketserver, threading
from pathlib import Path

import pytest

sync_api = pytest.importorskip("playwright.sync_api")
DOCS = Path(__file__).resolve().parent.parent / "docs"


@pytest.fixture(scope="module")
def page():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DOCS))
    handler.log_message = lambda *a, **k: None
    srv = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:  # 브라우저 미설치 환경
            srv.shutdown(); pytest.skip(f"chromium 없음: {e}")
        pg = b.new_page()
        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/")
        pg.wait_for_timeout(2000)
        yield pg
        b.close(); srv.shutdown()


BASE = json.loads((DOCS / "data" / "latest.json").read_text(encoding="utf-8"))


def read(page, mutate):
    d = copy.deepcopy(BASE)
    mutate(d)
    return page.evaluate("d => { const m = marketRead(d); const o = {}; m.items.forEach(x => o[x.key] = x.mean || ''); return {mean: o, line: m.readLine, ey: (m.items.find(x => x.key === 'ey') || {}).text || ''}; }", d)


def test_credit_never_says_no_stress_when_high_yield_is_elevated(page):
    def m(d):
        d["reduction_signals"]["R3"]["value"] = 14
        d["inputs"]["hy_3y_percentile"] = 97
    r = read(page, m)
    credit = r["mean"].get("credit", "").replace("스트레스가 없다고 단정하기 어려워요", "")
    assert "스트레스가 없" not in credit and "스트레스가 보이지 않" not in r["line"]
    assert "하이일드" in r["mean"]["credit"] and "하이일드" in r["line"]


def test_credit_says_calm_only_when_both_are_low(page):
    def m(d):
        d["reduction_signals"]["R3"]["value"] = 14
        d["inputs"]["hy_3y_percentile"] = 40
    r = read(page, m)
    assert "스트레스가 없" in r["mean"]["credit"]


def test_rate_meaning_has_no_nominal_vs_earnings_yield_claim(page):
    r = read(page, lambda d: None)
    assert "이익수익률" not in r["mean"].get("rate", "") and "현금을 줄여" not in r["mean"].get("rate", "")


def test_equity_vs_bond_row_uses_real_yield_when_available(page):
    def with_tips(d):
        now = d["price_snapshot"]["macro"]["us_10y"]
        d["price_snapshot"]["macro"]["us_10y_real"] = {"value": 2.0, "date": now["date"], "series": [2.0, 2.0], "series_start": now["date"]}
    assert "TIPS" in read(page, with_tips)["ey"]
    def without(d):
        d["price_snapshot"]["macro"].pop("us_10y_real", None)
    assert "정확한 비교는 아니에요" in read(page, without)["ey"]


def test_high_yield_card_is_not_called_optimistic_when_percentile_is_high(page):
    def card(hy_pct):
        return page.evaluate("""([v, p]) => { const old = todayData; todayData = {inputs: {hy_3y_percentile: p}};
            const r = macroAction({key: 'hy_oas'}, {hy_oas: {value: v, series: [v, v]}}); todayData = old; return r.text; }""", [3.77, hy_pct])
    assert "낙관적" not in card(97) and "높은 편" in card(97)
    assert "낙관적" in card(40)
