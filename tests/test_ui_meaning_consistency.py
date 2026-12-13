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


def _fx(page, dxy_series, krw_series):
    return page.evaluate("""([dx, kr]) => {
      const mk = a => ({value: a[a.length - 1], series: a});
      const macro = {dxy: mk(dx), usd_krw: mk(kr)};
      return {dxy: macroAction({key: 'dxy', kind: 'pct'}, macro).text, krw: macroAction({key: 'usd_krw', kind: 'pct'}, macro).text};
    }""", [dxy_series, krw_series])


def test_dollar_index_up_but_won_flat_cards_do_not_contradict(page):
    # 달러지수 +2.5%, 원/달러 −0.8%(사용자가 본 화면과 같은 상황)
    out = _fx(page, [100.0] * 20 + [102.5], [1335.0] * 20 + [1324.0])
    assert "원화 약세와 신흥국" not in out["dxy"] and "원/달러 환율은 -0.8%" in out["dxy"]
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


def test_plan_rows_do_not_forbid_the_cash_deployment_the_ladder_prescribes(page):
    rows = page.evaluate("() => [PLAN_ROWS.B[1], PLAN_ROWS.C[1]]")
    for t in rows:
        assert "D·E" in t or "D·E 규칙" in t, t            # '투입을 늘리지 않는다'는 문장은 D·E 예외를 함께 적어야 한다


def test_score_panel_states_which_advice_wins(page):
    txt = page.evaluate("() => document.getElementById('score-details').innerText")
    assert "지금 할 일’을 따르세요" in txt or "지금 할 일'을 따르세요" in txt
