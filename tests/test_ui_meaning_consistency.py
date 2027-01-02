"""① 탭 '지금 시장 상황'의 의미 문장이 같은 데이터의 반대 사실과 충돌하지 않는지 확인한다.
브라우저(Playwright)가 없으면 건너뛴다. 실제 docs/index.html의 marketRead()를 그대로 호출한다."""
import copy, functools, http.server, json, socketserver, threading
from pathlib import Path

import pytest
from score_engine import compute_score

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
        # Evaluate the published snapshot at its own timestamp. Delivery delays are tested separately.
        from datetime import datetime
        pg.clock.set_fixed_time(datetime.fromisoformat(BASE["generated_at_utc"].replace("Z", "+00:00")))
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
    assert "두 지표가 모두 주의 기준 미만" in r["mean"]["credit"]
    assert "배제할 수는 없어요" in r["mean"]["credit"]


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
    assert "실질금리 미확인" in read(page, without)["ey"]
    d = copy.deepcopy(BASE)
    without(d)
    assert "이 비교는 하지 않아요" in _rows(page, d)["rows"]["ey"]["mean"]


def test_high_yield_card_is_not_called_optimistic_when_percentile_is_high(page):
    def card(hy_pct):
        return page.evaluate("""([v, p]) => { const old = todayData; todayData = {inputs: {hy_3y_percentile: p}};
            const r = macroAction({key: 'hy_oas'}, {hy_oas: {value: v, series: [v, v]}}); todayData = old; return r.text; }""", [3.77, hy_pct])
    assert "낙관적" not in card(97) and "높은 편" in card(97)
    assert "낙관적" in card(40)


def _fx(page, dxy_series, krw_series):
    return page.evaluate("""([dx, kr]) => {
      const mk = a => ({value: a[a.length - 1], series: a});
      const macro = {dxy: mk(dx), usd_krw: mk(kr)};
      return {dxy: macroAction({key: 'dxy', kind: 'pct'}, macro).text, krw: macroAction({key: 'usd_krw', kind: 'pct'}, macro).text};
    }""", [dxy_series, krw_series])


def test_dollar_index_up_but_won_flat_cards_do_not_contradict(page):
    # 달러지수 +2.5%, 원/달러 −0.8%(사용자가 본 화면과 같은 상황)
    out = _fx(page, [100.0] * 20 + [102.5], [1335.0] * 20 + [1324.0])
    assert "원화 약세와 신흥국" not in out["dxy"] and "원/달러 환율은 −0.8%" in out["dxy"]
    assert "달러지수는 같은 기간 +2.5%" in out["krw"] and "약해지지 않았어요" in out["krw"]


def test_dollar_cards_keep_the_action_but_not_the_unverified_generalization(page):
    # 대응(환전은 나눠서)은 유지하고, 검증 안 된 일반론(원화 약세·신흥국 경향)은 어떤 경우에도 쓰지 않는다
    for dxy, krw in (([100.0] * 20 + [102.5], [1300.0] * 20 + [1345.0]),    # 함께 상승
                     ([100.0] * 20 + [102.5], [1335.0] * 20 + [1324.0])):  # 따로 움직임
        out = _fx(page, dxy, krw)
        assert "나눠서" in out["dxy"] and "대응 참고" in out["dxy"]
        assert "신흥국" not in out["dxy"] and "경향이 있어요" not in out["dxy"]


def test_every_macro_card_with_a_value_has_an_action(page):
    """③의 모든 지표 카드는 값이 있으면 '대응 참고'(조언)가 있어야 한다(프로그램 목적: 반응이 아니라 대응)."""
    missing = page.evaluate("""() => {
      const macro = todayData.price_snapshot.macro, out = [];
      MACRO_CARDS.forEach(c => { if (macroVal(macro, c.key) !== null) { const a = macroAction(c, macro); if (!a || !/대응 참고/.test(a.text)) out.push(c.key); } });
      return out;
    }""")
    assert missing == [], f"조언이 없는 카드: {missing}"


def test_every_judged_market_row_has_an_action(page):
    """① 시장 상황의 판단 가능한 모든 행에 '대응' 줄이 있어야 한다."""
    r = page.evaluate("d => marketRead(d).items.filter(x => x.level !== 'sn').filter(x => !x.act).map(x => x.key)", BASE)
    assert r == [], f"대응이 없는 행: {r}"


def test_action_lines_never_tell_to_buy_in_lump_sum_or_sell_on_signal(page):
    """대응 문장은 계획 기본값(유지·분할·±5%p)과 반대로 가지 않는다."""
    acts = page.evaluate("d => marketRead(d).items.map(x => x.act || '')", BASE)
    for a in acts:
        assert "전량" not in a and "일시금으로 넣으세요" not in a and "팔으세요" not in a, a


# ===================== 화면 사이의 일관성(같은 사실을 다른 곳에서 다르게 말하지 않는다) =====================
import re as _re

HTML = (DOCS / "index.html").read_text(encoding="utf-8")


def _scenario(page, mutate):
    d = copy.deepcopy(BASE)
    mutate(d)
    d["result"] = compute_score(d["inputs"]).to_dict()
    return page.evaluate("""d => {
      const m = marketRead(d), lv = {};
      m.items.forEach(x => lv[x.key] = x.level);
      // ③ 종합 박스를 이 시나리오로 다시 그린 뒤 글자만 읽는다
      renderMacroStrategy(d);
      const box = document.getElementById('macro-strategy').innerText;
      return {lv, box, n1: m.n1, n2: m.n2};
    }""", d)


def _set_vix(v):
    def f(d):
        it = d["price_snapshot"]["macro"]["vix"]; it["value"] = v; it["series"][-1] = v
        d["inputs"]["vix"] = v
    return f


@pytest.mark.parametrize("v,expect", [(19.9, "s0"), (20.0, "s1"), (27.9, "s1"), (28.0, "s2"), (35.0, "s2")])
def test_vix_level_matches_the_banner_threshold_and_macro_box(page, v, expect):
    r = _scenario(page, _set_vix(v))
    assert r["lv"]["vix"] == expect
    in_box = "VIX — " in r["box"]
    assert in_box == (expect != "s0")                      # ③ 박스는 ①이 주의·경계로 본 것만 센다
    if expect == "s2":
        assert "VIX — 경계" in r["box"]
    if expect == "s1":
        assert "VIX — 주의" in r["box"]


def test_banner_uses_the_single_vix_judgement_not_its_own_number():
    assert "judgeVix(inputs.vix).level === 's2'" in HTML
    assert not _re.search(r"inputs\.vix\s*>=\s*\d", HTML), "‘VIX 과열’ 경고에 숫자가 다시 박혔어요"


def test_vix_numbers_live_only_in_TH(page):
    """VIX 단계를 가르는 숫자(15·20·28)가 judgeVix/TH 밖에서 비교식으로 쓰이지 않는다."""
    body = HTML.replace(HTML[HTML.index("function judgeVix"):HTML.index("function vixRangeText")], "")
    assert not _re.search(r"vix[A-Za-z0-9_.]*\s*(>=|<|>)\s*(15|20|28)\b", body, _re.I)
    assert not _re.search(r"\bv\s*<\s*(15|20|28)\b.*VIX|VIX.*\bv\s*<\s*(15|20|28)\b", body)


def _vix_everywhere(page, v):
    def f(d):
        it = d["price_snapshot"]["macro"]["vix"]; it["value"] = v; it["series"][-1] = v
        d["inputs"]["vix"] = v
    d = copy.deepcopy(BASE); f(d)
    d["result"] = compute_score(d["inputs"]).to_dict()
    return page.evaluate("""d => {
      const j = judgeVix(d.price_snapshot.macro.vix.value, d.price_snapshot.macro.vix.series.slice(-6)[0]);
      const m = marketRead(d), row = m.items.find(x => x.key === 'vix');
      const card = macroAction({key: 'vix', kind: 'pct'}, d.price_snapshot.macro);
      renderMacroStrategy(d);
      const box = document.getElementById('macro-strategy').innerText;
      const inp = Object.assign({}, d.inputs, {__missing: []});
      const risk = (localCompute(inp).risk_warnings || []).includes('VIX 과열');
      const note = macroNoteBody({key: 'vix'}, d.price_snapshot.macro);
      return {j, row: {level: row.level, mean: row.mean, act: row.act}, card, box, risk, note, read: m.readLine};
    }""", d)


@pytest.mark.parametrize("v", [x / 2 for x in range(18, 91)] + [14.99, 15.0, 19.99, 20.0, 27.99, 28.0])
def test_grid_vix_is_judged_the_same_on_every_screen(page, v):
    r = _vix_everywhere(page, v)
    j = r["j"]
    assert r["row"]["level"] == j["level"]                                   # ① 단계
    assert r["card"]["warn"] == (j["level"] != "s0")                         # ③ 카드 경고
    assert (j["band"] and j["head"] in r["card"]["text"])                    # ③ 카드가 같은 문장
    assert j["plan"] in r["card"]["text"] and j["plan"] == r["row"]["act"]   # 조언은 ①과 ③이 같은 문장
    assert j["read"] == r["row"]["mean"] and j["read"] in r["card"]["text"]
    assert ("VIX — " in r["box"]) == (j["level"] != "s0")                    # ③ 종합 박스
    assert r["risk"] == (j["level"] == "s2")                                 # 맨 위 경고
    assert j["name"] in r["note"] or j["level"] == "s2"                      # 카드 설명의 구간 이름
    assert r["row"]["act"] and r["card"]["text"].count("대응 참고") == 1     # 조언 필수·한 벌


def test_vix_advice_is_explanatory_and_never_contradicts_the_plan(page):
    for v in (12, 17, 24, 33):
        j = _vix_everywhere(page, v)["j"]
        assert "±" in j["read"] and ("알려주지 않아요" in j["read"] or "읽을 것" in j["read"] or "뜻은 아니에요" in j["read"])
        for bad in ("전량", "일시금으로 넣으세요", "팔으세요", "반등할 것", "곧 오릅니다"):
            assert bad not in j["plan"] + j["read"]

def test_macro_box_never_counts_more_alert_items_than_market_panel_marks(page):
    def m(d):
        d["inputs"]["vix"] = 22.0
        d["price_snapshot"]["macro"]["vix"]["value"] = 22.0; d["price_snapshot"]["macro"]["vix"]["series"][-1] = 22.0
    r = _scenario(page, m)
    for key, label in (("vix", "VIX"), ("rate", "10년 금리"), ("usd", "달러지수"), ("credit", "신용(회사채)")):
        assert (f"{label} — " in r["box"]) == (r["lv"][key] in ("s1", "s2")), (key, r["lv"][key], r["box"])


def test_credit_badge_is_not_calm_when_high_yield_is_elevated(page):
    def m(d):
        d["reduction_signals"]["R3"]["value"] = 14; d["inputs"]["hy_3y_percentile"] = 97
    assert _scenario(page, m)["lv"]["credit"] in ("s1", "s2")   # 배지가 '해당 없음'인데 본문은 '하이일드 높음'이던 모순


def test_limits_text_is_generated_from_the_same_thresholds(page):
    txt = page.evaluate("() => { renderMarket(); return document.getElementById('limits-th').textContent; }")
    th = page.evaluate("() => TH")
    for v in (th["VIX1"], th["VIX2"], th["PCT1"], th["PCT2"], th["DD1"], th["DD2"]):
        assert str(v) in txt
    assert "VIX 20·28" in txt


def test_no_stale_vix_30_literals_remain():
    assert "VIX 20·30" not in HTML and "경계 해당: 30↑" not in HTML and "VIX 30 이상" not in HTML


def test_only_market_states_are_lettered_and_rebalancing_is_separate(page):
    assert page.evaluate("Object.keys(PLAN_ROWS)") == ['A', 'B', 'C']
    summary = page.locator("#sum-body").inner_text()
    plan = page.locator("#plan-body").inner_text()
    assert "정기 매수와 비중 조정은 별개" in summary
    assert "실제 비중 미확인" in plan and "65~75%" in plan
    assert "해당하지 않는 상황" not in HTML and "D·E" not in HTML
    assert page.locator("#scenario-guide").count() == 1
    assert page.locator("#reduce-grid .reduce-rule").count() == 2
    assert "집계에서 제외" in page.locator("#reduce-foot summary").inner_text()


def test_score_panel_states_which_advice_wins(page):
    assert page.locator("#pane-score #score-details, #pane-score #buy-pct").count() == 0
    assert "평소 금액의" not in page.locator("#sum-body").inner_text()
    assert page.locator("#sum-body .brief dd").count() == 5
    page.locator("#pane-score .research-link").click()
    try:
        assert page.locator("#pane-oos").is_visible()
        assert "기본 계획 확인" in page.locator("#pane-oos .research-link").inner_text()
        assert not page.locator("#score-details").is_visible()
        page.locator("#open-lab").click()
        assert page.locator("#score-details").is_visible()
        assert "실제 매수 지시가 아니에요" in page.locator("#score-details").inner_text()
        assert page.locator("#lab .formula").count() == 5
        assert "공포·탐욕을 빼고" in page.locator("#percentile-txt").inner_text()
        assert page.locator("#buyval-body details").count() == 2
    finally:
        page.evaluate("document.querySelector('#lab').open = false")
        page.locator("#pane-oos .research-link").click()


def test_fixed_window_results_match_offline_audit(page):
    from scripts.audit_evidence import replay, sample
    trades = sample()
    assert len(trades) == 34
    rows = page.locator("#audit-sample tbody tr")
    for i, mode in enumerate(("DCA", "v5", "matched")):
        result = replay(trades, mode, 0.001)
        assert rows.nth(i).locator("td").all_text_contents() == [
            f"${result[-1]:,.2f}", f"{abs(result[1]):.2f}%"]


@pytest.mark.parametrize("width",[320,360,768,1280])
def test_mobile_research_and_summary(page, width):
    viewport = page.viewport_size
    try:
        page.set_viewport_size({"width":width, "height":840})
        for tab in ("score","oos"):
            page.evaluate("tab=>showTab(tab)",tab)
            if tab=="oos":
                page.evaluate("document.querySelectorAll('#pane-oos details').forEach(d=>d.open=true)")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    finally:
        page.evaluate("document.querySelectorAll('#pane-oos details').forEach(d=>d.open=false);showTab('score')")
        page.set_viewport_size(viewport)


# ===================== 금리·달러·환율·신용: 값 격자 일관성 =====================
def _set_series(d, key, prev, cur):
    it = d["price_snapshot"]["macro"][key]
    it["series"] = [prev] * 40 + [cur] * 20
    it["value"] = cur


def _all_screens(page, d):
    d["result"] = compute_score(d["inputs"]).to_dict()
    return page.evaluate("""d => {
      const m = marketRead(d), lv = {}, mean = {}, act = {};
      m.items.forEach(x => { lv[x.key] = x.level; mean[x.key] = x.mean; act[x.key] = x.act; });
      renderMacroStrategy(d);
      const box = document.getElementById('macro-strategy').innerText;
      const mc = d.price_snapshot.macro, old = todayData; todayData = d;
      const card = {};
      ['us_10y', 'us_2y', 'dxy', 'usd_krw', 'hy_oas'].forEach(k => { const r = macroAction({key: k, kind: k.startsWith('us_') ? 'diff' : 'pct'}, mc); card[k] = r; });
      todayData = old;
      return {lv, mean, act, box, card};
    }""", d)


RATE_GRID = [(v, ch) for v in (3.5, 4.5, 4.99, 5.0, 5.4) for ch in (-0.6, -0.26, -0.2, 0.0, 0.24, 0.25, 0.49, 0.5, 0.8)]

@pytest.mark.parametrize("v,ch", RATE_GRID)
def test_grid_rate_same_level_on_every_screen(page, v, ch):
    d = copy.deepcopy(BASE); _set_series(d, "us_10y", round(v - ch, 4), v)
    r = _all_screens(page, d); j = page.evaluate("([v, ch]) => judgeRate('10y', v, ch)", [v, round(v - (v - ch), 6)])
    assert r["lv"]["rate"] == j["level"]
    assert r["card"]["us_10y"]["warn"] == (j["level"] != "s0")
    assert j["plan"] in r["card"]["us_10y"]["text"] and j["plan"] == r["act"]["rate"]
    assert j["read"] == r["mean"]["rate"] and j["read"] in r["card"]["us_10y"]["text"]
    assert ("10년 금리 — " in r["box"]) == (j["level"] != "s0")


DXY_GRID = [(dx, kr) for dx in (-3.5, -1.6, 0.0, 1.4, 1.51, 2.9, 3.01, 4.0) for kr in (-4.0, -0.8, 0.0, 1.51, 2.9, 3.01, 5.0)]

@pytest.mark.parametrize("dx,kr", DXY_GRID)
def test_grid_dollar_and_won_never_contradict(page, dx, kr):
    d = copy.deepcopy(BASE); _set_series(d, "dxy", 100.0, round(100.0 * (1 + dx / 100), 4)); _set_series(d, "usd_krw", 1300.0, round(1300.0 * (1 + kr / 100), 4))
    r = _all_screens(page, d); dxy, krw = r["card"]["dxy"]["text"], r["card"]["usd_krw"]["text"]
    lvd = "s2" if dx >= 3 else "s1" if dx >= 1.5 else "s0"  # 경계값은 부동소수점 오차를 피해 0.01 위로 잡았다
    assert r["lv"]["usd"] == lvd and r["card"]["dxy"]["warn"] == (lvd != "s0") and r["mean"]["usd"] in dxy
    assert r["act"]["usd"] in dxy
    assert ("원/달러 — " in r["box"]) == (kr >= 3) and r["card"]["usd_krw"]["warn"] == (kr >= 3)
    for t in (dxy, krw):
        assert "신흥국" not in t and "경향이 있어요" not in t and "대응 참고" in t
    # 달러지수는 올랐는데 원화는 그만큼 안 약해졌다면 두 카드가 서로 그 사실을 말한다
    if dx >= 1.5 and kr < 1.5:
        assert "달러지수만큼 약해지지 않았어요" in dxy
    if dx >= 1.5 and kr >= 1.5:
        assert "원화도 함께" in dxy


CREDIT_GRID = [(b, hy, hp) for b in (40, 69.9, 70, 89.9, 90, 97) for hy in (3.0, 3.9, 4.0, 5.9, 6.0, 7.9, 8.0) for hp in (40, 89.9, 90, 97)]

@pytest.mark.parametrize("b,hy,hp", CREDIT_GRID)
def test_grid_credit_row_and_high_yield_card_agree(page, b, hy, hp):
    d = copy.deepcopy(BASE)
    d["reduction_signals"]["R3"].update(value=b, on=b >= 90)
    d["inputs"].update(credit_spread_percentile=b, hy_3y_percentile=hp)
    _set_series(d, "hy_oas", hy, hy)
    r = _all_screens(page, d); lv = r["lv"]["credit"]; mean = r["mean"]["credit"]; card = r["card"]["hy_oas"]
    hy_alert = hy >= 6 or hp >= 90
    baa_lvl = 2 if b >= 90 else 1 if b >= 70 else 0
    assert card["warn"] == hy_alert                                           # 하이일드 카드의 경고는 하이일드 기준만
    assert (lv != "s0") == (hy_alert or baa_lvl > 0)                          # ① 단계는 둘 중 높은 쪽
    if hy_alert:
        assert lv != "s0" and "스트레스가 없어요" not in mean                 # 카드는 ‘높음’인데 행이 ‘없음’이던 모순
    if lv != "s0":
        assert "스트레스가 없어요" not in mean
    assert ("두 지표가 모두 주의 기준 미만" in mean) == (lv == "s0")
    assert "판단을 보류" not in r["box"]
    assert ("신용(회사채) — " in r["box"]) == (lv != "s0")
    if hy_alert and baa_lvl == 0:
        assert "하이일드" in mean
    assert r["act"]["credit"] and "대응 참고" in card["text"]


def test_one_month_window_is_the_same_in_row_and_card(page):
    """① 행은 20거래일, ③ 카드는 21관측치를 쓰던 어긋남: 경계값(+0.25%p)에서 둘이 갈리지 않는다."""
    d = copy.deepcopy(BASE)
    it = d["price_snapshot"]["macro"]["us_10y"]; it["value"] = 4.30
    it["series"] = [4.0] * 39 + [4.05] + [4.30] * 20   # 20거래일 전 4.05(+0.25), 21거래일 전 4.00(+0.30)
    r = _all_screens(page, d)
    assert r["lv"]["rate"] == "s1" and r["card"]["us_10y"]["warn"] is True


def test_dollar_index_note_has_no_unverified_emerging_market_claim():
    assert "신흥국 자금 유출" not in HTML


@pytest.mark.parametrize("args,expect", [
    ((4.99, 0.0), "s0"), ((5.0, 0.0), "s1"), ((4.0, 0.24), "s0"), ((4.0, 0.25), "s1"), ((4.0, 0.49), "s1"), ((4.0, 0.5), "s2"), ((4.0, -0.9), "s0"),
])
def test_rate_thresholds_match_the_written_criteria(page, args, expect):
    """판정 함수끼리 일치하는 것과 별개로, 화면에 적힌 기준(10년물 5%·20거래일 +0.25/+0.5%p)과 실제 판정이 같은지 본다."""
    assert page.evaluate("([v, ch]) => judgeRate('10y', v, ch).level", list(args)) == expect


@pytest.mark.parametrize("args,expect", [
    ((3.0, 89.9), "s0"), ((3.0, 90), "s1"), ((5.9, 40), "s0"), ((5.9, 95), "s1"), ((6.0, 40), "s2"), ((8.0, 40), "s2"),
])
def test_high_yield_thresholds_match_the_written_criteria(page, args, expect):
    assert page.evaluate("([v, p]) => judgeHy(v, p).level", list(args)) == expect


def test_display_thresholds_equal_the_validated_rule_thresholds(page):
    """① 단독 행(낙폭·밸류·신용 백분위)은 판정 함수가 하나뿐이라 화면끼리 어긋날 일은 없지만,
    ‘대응 계획·판정’ 카드가 쓰는 검증 규칙(reduction_signals.thresholds)과 숫자가 달라지면 같은 지표를 두 번 다르게 부르게 된다."""
    th = BASE["reduction_signals"]["thresholds"]
    ui = page.evaluate("() => TH")
    assert ui["DD2"] == th["drawdown_pct"], "경계 낙폭 기준이 조정장 판정(−10%)과 달라졌어요"
    assert ui["PCT2"] == th["cape_percentile"] == th["credit_percentile"], "경계 백분위 기준이 ‘시장이 비쌈’·‘신용 불안’ 판정과 달라졌어요"


# ===================== 낙폭·밸류·주식 vs 국채·심리: 3줄 형식과 기준 =====================
def _rows(page, d):
    return page.evaluate("d => { const m = marketRead(d), o = {}; m.items.forEach(x => o[x.key] = {level: x.level, what: x.what, mean: x.mean, act: x.act, text: x.text}); return {rows: o, line: m.readLine}; }", d)


def test_every_judged_row_has_what_meaning_and_plan(page):
    r = _rows(page, copy.deepcopy(BASE))["rows"]
    for k, x in r.items():
        if x["level"] == "sn":
            continue
        assert x["what"] and x["mean"] and x["act"], (k, x)


def test_rendered_rows_show_the_three_labels(page):
    page.evaluate("renderMarket()")
    controls = page.locator("#mkt-body .read-more")
    assert controls.count() >= 8
    toggle = page.locator("#toggle-explanations")
    toggle.click()
    assert page.locator("#mkt-body .read-more[open]").count() == controls.count()
    html = page.locator("#mkt-body").inner_text()
    toggle.click()
    assert page.locator("#mkt-body .read-more[open]").count() == 0
    assert html.count("무엇을 재나") >= 8 and html.count("지금 값") >= 8 and html.count("계획 ·") >= 8


@pytest.mark.parametrize("dd,up,expect", [(4.9, True, "s0"), (5.0, True, "s1"), (4.0, False, "s1"), (9.9, True, "s1"), (10.0, True, "s2")])
def test_sp_thresholds_match_written_criteria(page, dd, up, expect):
    def m(d):
        r2 = d["reduction_signals"]["R2"]; r2["drawdown_pct"] = dd; r2["close"] = 100.0; r2["sma200"] = 90.0 if up else 110.0
        r2["high"] = 100.0 / (1 - dd / 100); r2["on"] = (dd >= 10 and not up)
    d = copy.deepcopy(BASE); m(d)
    assert _rows(page, d)["rows"]["sp"]["level"] == expect


def test_sp_text_matches_the_state(page):
    def mk(dd, up, on):
        d = copy.deepcopy(BASE); r2 = d["reduction_signals"]["R2"]
        r2.update(drawdown_pct=dd, close=100.0, sma200=90.0 if up else 110.0, high=100.0 / (1 - dd / 100), on=on)
        return _rows(page, d)
    on = mk(12.0, False, True)["rows"]["sp"]
    assert "이미 해당해요" in on["mean"] and "조정장(C)" in on["act"] and "손절하지 않아요" in on["act"]
    near = mk(9.6, False, False)
    assert "0.4%p 모자라요" in near["rows"]["sp"]["mean"] and "0.4%p 남았어요" in near["line"]
    above = mk(6.0, True, False)["rows"]["sp"]
    assert "평균 위" in above["mean"] and "이미 해당" not in above["mean"]


@pytest.mark.parametrize("pct,expect", [(69.9, "s0"), (70, "s1"), (89.9, "s1"), (90, "s2")])
def test_valuation_thresholds_match_written_criteria(page, pct, expect):
    d = copy.deepcopy(BASE); d["reduction_signals"]["R1"]["value"] = pct
    row = _rows(page, d)["rows"]["val"]
    assert row["level"] == expect
    assert ("일정을 앞당겨" in row["act"]) == (expect != "s0") and ("낮거나 같았어요" in row["mean"])


def test_nasdaq_row_never_says_more_when_it_fell_less(page):
    def mk(nd, sp):
        d = copy.deepcopy(BASE); d["price_snapshot"]["nasdaq100_drawdown_pct"] = nd; d["reduction_signals"]["R2"]["drawdown_pct"] = sp
        return _rows(page, d)["rows"]["nd"]["mean"]
    assert "더 내렸어요" in mk(15.7, 9.6) and "덜 내렸어요" in mk(5.0, 9.6) and "비슷해요" in mk(9.0, 9.6)


@pytest.mark.parametrize("v,wk,band,word", [(15, 30, "극단적 공포", "더 커졌어요"), (24, 34, "극단적 공포", "더 커졌어요"), (25, 34, "공포", "더 커졌어요"), (50, 50, "중립", "같아요"), (70, 55, "탐욕", "나아졌어요"), (90, 80, "극단적 탐욕", "나아졌어요")])
def test_fear_greed_row_names_the_band_and_trend_correctly(page, v, wk, band, word):
    d = copy.deepcopy(BASE); d["input_details"]["fear_greed"]["value"] = v; d["input_details"]["fear_greed"]["week_ago"] = wk
    mean = _rows(page, d)["rows"]["fg"]["mean"]
    assert f'"{band}" 구간' in mean and word in mean
    assert "바닥이나 꼭대기라는 신호는 아니에요" in mean


def test_equity_vs_bond_meaning_matches_the_sign(page):
    def mk(tips):
        d = copy.deepcopy(BASE); now = d["price_snapshot"]["macro"]["us_10y"]
        d["price_snapshot"]["macro"]["us_10y_real"] = {"value": tips, "date": now["date"], "series": [tips, tips], "series_start": now["date"]}
        return _rows(page, d)["rows"]["ey"]["mean"]
    for rate in (4.0, 1.0):
        assert "미래 수익률을 보장하지 않아요" in mk(rate)
    assert "%p 높아요" in mk(4.0) and "%p 낮아요" in mk(1.0)   # 부호가 뒤집히면 문장 앞뒤가 서로 어긋난다


def test_summary_line_does_not_embed_the_long_sp_paragraph(page):
    d = copy.deepcopy(BASE); r2 = d["reduction_signals"]["R2"]
    r2.update(drawdown_pct=9.6, close=100.0, sma200=110.0, high=100.0 / (1 - 0.096), on=False)
    line = _rows(page, d)["line"]
    assert "현황이고, 더 떨어질지는" not in line and "0.4%p 남았어요" in line


def test_sp_gap_to_average_is_measured_against_the_average(page):
    d = copy.deepcopy(BASE); r2 = d["reduction_signals"]["R2"]
    r2.update(drawdown_pct=9.6, close=7066.0, sma200=7374.0, high=7817.0, on=False)
    assert "평균보다 약 4.2% 아래" in _rows(page, d)["rows"]["sp"]["mean"]       # (7374−7066)/7374, 평균이 기준


def test_fear_greed_difference_uses_the_numbers_shown_on_screen(page):
    d = copy.deepcopy(BASE); d["input_details"]["fear_greed"]["value"] = 24.4; d["input_details"]["fear_greed"]["week_ago"] = 33.6
    mean = _rows(page, d)["rows"]["fg"]["mean"]
    assert "일주일 전(34)보다 10 내려" in mean                                   # 24와 34로 보이는데 '9 내려'라고 쓰면 어긋난다


# ===================== 맨 위 경고(점수 입력)와 ① 행이 같은 기준을 쓴다 =====================
def _banner_risks(page, **over):
    d = copy.deepcopy(BASE); d["inputs"].update(over)
    return page.evaluate("d => localCompute(Object.assign({}, d.inputs, {__missing: []})).risk_warnings || []", d)


@pytest.mark.parametrize("v", [69.9, 89.9, 90, 97])
def test_banner_cape_matches_valuation_row(page, v):
    d = copy.deepcopy(BASE); d["reduction_signals"]["R1"]["value"] = v
    row_high = _rows(page, d)["rows"]["val"]["level"] == "s2"
    assert ("CAPE 역사 고평가권" in _banner_risks(page, cape_percentile=v)) == row_high


@pytest.mark.parametrize("v", [69.9, 89.9, 90, 97])
def test_banner_credit_matches_credit_row(page, v):
    d = copy.deepcopy(BASE); d["reduction_signals"]["R3"]["value"] = v; d["inputs"]["hy_3y_percentile"] = 10
    row_high = _rows(page, d)["rows"]["credit"]["level"] == "s2"
    assert ("신용 스프레드 역사적 확대" in _banner_risks(page, credit_spread_percentile=v)) == row_high


@pytest.mark.parametrize("v", [60, 75.49, 75.5, 76, 79.9, 80, 80.1, 90])
def test_display_band_and_unrounded_v5_warning_have_distinct_limits(page, v):
    name = page.evaluate("v => fgBand(v)", v)
    assert name == ("극단적 탐욕" if v >= 75.5 else "탐욕")
    assert ("Extreme Greed 국면" in _banner_risks(page, fear_greed=v)) == (v >= 80)


def test_conflicting_credit_evidence_blocks_guidance(page):
    d = copy.deepcopy(BASE)
    d["reduction_signals"]["R3"]["value"] = 99 if d["inputs"]["credit_spread_percentile"] != 99 else 10
    assert "추세 신호와 근거를 확인할 수 없어 판단을 보류" in _all_screens(page, d)["box"]


def test_banner_has_no_hardcoded_percentile_numbers():
    import re
    seg = HTML[HTML.index("risks.push('CAPE"): HTML.index("risks.push('신용 스프레드")]
    assert not re.search(r"(cape|spread|fg)\s*>=\s*\d", seg)


@pytest.mark.parametrize("alerts,watches,expected", [(0,0,False), (0,2,False), (0,3,True), (1,0,True)])
def test_caution_cutoffs(page, alerts, watches, expected):
    assert page.evaluate("([a,w])=>meetsCaution(a,w)", [alerts,watches]) is expected


@pytest.mark.parametrize("dd,below,expected", [(4.9623,False,"0/2"),(6.01,True,"1/2"),(10,False,"1/2"),(10,True,"2/2")])
def test_correction_requires_both_conditions(page, dd, below, expected):
    d = copy.deepcopy(BASE)
    d["reduction_signals"]["R2"].update(drawdown_pct=dd, close=100-dd,
        high=100, sma200=101-dd if below else 100-dd, on=below and dd >= 10)
    state, text = page.evaluate("""d=>{
        const old = todayData;
        try {
          todayData=d;
          const st=planState();
          return [st.cur,correctionRuleText(st.r2)];
        } finally { todayData=old; }
    }""", d)
    assert expected in text
    assert (state == "C") == (expected == "2/2")


def test_display_near_boundaries(page):
    assert page.evaluate("dropText(4.9623)") == "4.96"
    assert page.evaluate("Number(dropText(9.999)) < 10 && Number(rankText(89.999)) < 90")
    assert "0.01%p 미만" in page.evaluate("judgeSp({close:90.001, high:100, drawdown_pct:9.999, sma200:91, on:false}).read")


def test_simulation_keeps_observed_state(page):
    before = page.locator("#sum-body").inner_text(), page.locator("#risk-list").inner_text()
    page.evaluate("""()=>{const el=document.getElementById('in-per');el.value=el.valueAsNumber>=90?10:99;return recalc()}""")
    try:
        assert "가정값" in page.locator("#score-mode").inner_text()
        assert before == (page.locator("#sum-body").inner_text(), page.locator("#risk-list").inner_text())
    finally:
        page.evaluate("async()=>{await loadTodayData(); afterLoad()}")
    assert "수집값 기준" in page.locator("#score-mode").inner_text()


@pytest.mark.parametrize("value,tag", [("64.999","<65.00%"),("65","65.00%"),("75","75.00%"),("75.001",">75.00%")])
def test_weight_edges(page, value, tag):
    page.locator("#scenario-guide summary").click()
    field=page.get_by_label("현재 주식 비중 (%)")
    try:
        field.fill(value)
        row = page.locator("#stress-path tbody tr").first
        assert row.locator("td").nth(2).inner_text() == tag
        assert (row.locator("td").nth(3).inner_text()=="유지") == (65<=float(value)<=75)
    finally:
        field.fill("70")
        page.locator("#scenario-guide summary").click()


def test_decision_safety(page):
    # Use the published data at its own timestamp. All edits are local in memory.
    result = page.evaluate("""async () => {
      const original = todayData, copy = () => JSON.parse(JSON.stringify(original));
      const text = id => document.getElementById(id).textContent;
      const frame = () => [text('sum-body'),text('risk-list'),text('oos-body')];
      const errors = [];
      try {
        const before = frame();
        for (const [,id] of Object.values(CARD_KEYS)) {
          const e = document.getElementById(id);
          e.value = e.value === e.min ? e.max : e.min;
          await recalc();
          if (JSON.stringify(before)!==JSON.stringify(frame())) errors.push(id);
        }
        for (const v of ['87', -1, 101]) {
          const bad = copy();
          bad.price_snapshot.nasdaq100_drawdown_pct = v;
          if (!payloadProblem(bad)) errors.push('nasdaq');
        }
        for (const edge of [20,40,60,80]) {
          if (formatScore(edge-.001)!=='<'+edge || formatScore(edge+.001)!=='>'+edge ||
              formatScore(edge)!==edge.toFixed(1)) errors.push('bucket');
        }
        for (const change of [
          d=>d.generated_at_utc='2000-01-01T00:00:00Z',
          d=>d.result.buy_pct++,
          d=>d.inputs.fear_greed=null,
          d=>d.price_crosscheck=null
        ]) {
          todayData=copy(); change(todayData); refreshDelivery();
          if (text('buy-pct')!=='산출 불가' || text('score-num')!=='—' ||
             !text('sum-body').includes('보류') || document.querySelector('.macro-act') ||
             !document.getElementById('in-per').disabled) errors.push('stale');
          todayData=original; refreshDelivery();
        }
        todayData=null; afterLoad();
        if (text('sp-dd') || text('nd-dd') || text('sp-spark') || text('buy-pct')!=='—' ||
            document.querySelector('.exp-more')) errors.push('reset');
        return errors;
      } finally { await loadTodayData(); afterLoad(); }
    }""")
    assert not result


def test_macro_change_never_skips_a_missing_observation(page):
    assert page.evaluate("""() => {
      const series=[90,100,...Array(19).fill(101),102];
      const a = macroChangeText({series},{kind:'pct'});
      series[5]=null;
      return [a,seriesChange(series,'pct'),macroChangeText({series},{kind:'pct'})];
    }""") == ["20개 관측 전 대비 +2.0%", None, "변화 계산 보류 · 중간 관측값 누락"]


def test_manual_checks_have_no_market_side_effects(page):
    before = page.locator("#sum-body").text_content()
    values = page.evaluate("""() => {
      const el=id=>document.getElementById(id);
      const input=(id,v)=>{el(id).value=v;el(id).dispatchEvent(new Event('input',{bubbles:true}));};
      el('pe-example').click();
      const demo=el('pe-result').textContent;
      input('e1',0);
      const invalid=el('pe-result').textContent;
      input('adv',3);input('dec',1);
      const valid=el('breadth-result').textContent;
      input('dec',0.2);
      const fractional=el('breadth-result').textContent;
      input('adv',''); input('dec',''); el('pe-reset').click();
      return [demo, invalid, valid, fractional];
    }""")
    assert "22.67배" in values[0] and "+13.33%" in values[0]
    assert "양수" in values[1] and "22.67" not in values[1]
    assert "75.0%" in values[2] and "정수" in values[3]
    assert before == page.locator("#sum-body").text_content()


def test_rolling_audit_cash_limit_and_missing_days(page):
    data = page.evaluate("""async () => {
      const [d,r]=await Promise.all(['history_oos','history_oos_runs'].map(
        async f=>csvToObjects(await (await fetch('./data/'+f+'.csv')).text()).items));
      const first=d.slice(0,3), firstRuns=r.filter(x=>first.some(y=>x.sp500_date===y.sp500_date));
      const subset=[first[0],first[2]], skip=firstRuns.filter(x=>x.sp500_date!==first[1].sp500_date);
      const orders=[{price:100,budget:0},{price:100,budget:300},{price:80,budget:0}];
      return [!!firstRecords(first,firstRuns),firstRecords(subset,skip),firstRecords(first,skip),
        reliableRecord({...first[0],buy_pct:'299'}),reliableRecord({...first[0],ism:''}),
        ongoingResult(orders)];
    }""")
    assert data[:5] == [True, None, None, False, False]
    assert data[5]['wealth'] == pytest.approx(100+160/1.001)
    assert 20 < data[5]['loss'] < 20.1


def test_recheck_preserves_inputs_and_stays_on_hold(page):
    output = page.evaluate("""async () => {
      const original=todayData, get=window.fetch;
      let n=0;
      try {
        window.fetch=async()=>{n++;return {ok:true,json:async()=>original};};
        todayData=null; lastProbe=Date.now()-301000;
        await watchDelivery(); await watchDelivery();
        return [document.getElementById('wait-text').textContent,n,todayData];
      } finally { window.fetch=get; todayData=original; await watchDelivery(); }
    }""")
    assert "도착" in output[0] and output[1:] == [1, None]


def test_current_first_record_and_replay_against_python(page):
    import csv
    from datetime import datetime, time
    from zoneinfo import ZoneInfo
    from scripts.audit_evidence import replay

    with (DOCS / "data/history_oos_runs.csv").open(encoding="utf-8") as f:
        records = [r for r in csv.DictReader(f) if r["status"] == "recorded"]
    if not records or records[-1]["sp500_date"] != BASE["price_snapshot"]["sp500_date"]:
        pytest.skip("snapshot without matching history")
    trades = []
    for previous, current in zip(records, records[1:]):
        day = current["sp500_date"]
        cutoff = datetime.combine(datetime.fromisoformat(day), time(12), ZoneInfo("America/New_York"))
        budget = float(previous["buy_pct"]) if datetime.fromisoformat(previous["run_utc"]) <= cutoff else 0
        if budget > 100:
            # Independent replay expects fully funded orders.
            budget = min(budget, 100 + sum(100-t[2] for t in trades))
        trades.append((day, float(current["sp500_close"]), budget))
    rows = page.locator("#ongoing tbody tr")
    for i, orders in enumerate([trades, [(d, p, 50) for d, p, _ in trades], trades]):
        result = replay(orders, "DCA" if i == 0 else "v5", .001)
        assert rows.nth(i).locator("td").all_text_contents() == [
            f"${result[-1]:,.2f}", f"{abs(result[1]):.2f}%", f"{result[2]:.1f}%"]


def test_investor_replay_boundaries(page):
    assert page.evaluate("""()=>{
      const row={drawdown_pct:'0',sp500_close:'100',hy_3y_percentile:'30',credit_spread_percentile:'25',cape_percentile:'30'};
      const read=(dd,sma,nd)=>replayMarket({...row,drawdown_pct:String(dd)},[sma,nd,17,4,0,0,3]);
      return [read(0,99,1),read(0,99,10),read(10,100,2),read(10,101,2),read(9.999,101,3),replayMarket(row,null)];
    }""") == ["A","B","B","C","A",None]


def test_forecasts_and_hold(page):
    assert page.evaluate("""()=>{
      const backup=todayData;
      try {
        const input=JSON.parse(JSON.stringify(todayData));
        input.market_review.outlook={quarter:'2020-03',target:'2020-12',eps:1,prior:1};
        if(reviewedOutlook(input))return false;
        todayData=null;renderSummary();
        return !document.getElementById('drivers')&&document.getElementById('auto-eps').textContent.includes('보류');
      }finally{todayData=backup;renderSummary();}
    }""")


def test_equal_spend_control(page):
    value = page.evaluate("""()=>{
       const score=ongoingResult([{price:100,budget:10},{price:101,budget:300},{price:105,budget:10}]);
       const control=ongoingResult([100,101,105].map(price=>({price,budget:score.spent/3})));
       return [score.spent,control.spent];
    }""")
    assert value==[210,210]


def test_world_outcomes_are_by_distinct_start_not_headlines(page):
    result=page.evaluate("""()=>{
      const series=Array.from({length:62},(_,i)=>({date:String(i).padStart(2,'0'),price:100}));
      series[6].price=105;series[21].price=97;
      const div=document.createElement('div');
      div.innerHTML=worldStudy([{f:'00'},{f:'00'}],series);
      return [...div.querySelectorAll('tbody tr')].map(r=>[...r.cells].map(c=>c.textContent));
    }""")
    assert result==[['5거래일','1 / 1','5.00%','100.0%'],['20거래일','1 / 1','-3.00%','0.0%'],
                    ['60거래일','1 / 1','0.00%','0.0%']]


def test_world_bad_data_does_not_break_market(page):
    assert page.evaluate("""()=>{
      const backup=todayData, rec=worldRecords;
      try{
        todayData={...backup,public_watch:{asof:'2027-01-01',items:[{s:'sep',x:null}],errors:[]}};
        afterLoad();
        return !worldReady && we('status').textContent.includes('보류') &&
          !worldLink('javascript:alert(1)','bad').includes('href') &&
          !worldLink('https://untrusted.example/','bad').includes('href');
      }finally{todayData=backup;worldRecords=rec;renderWorld();}
    }""")
