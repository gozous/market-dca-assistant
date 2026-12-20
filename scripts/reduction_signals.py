"""비중 축소 검토 신호(점수와 별개). 규칙은 claude/sell-rule-prereg-2026-10-31.md에 고정했고, 검증 결과는 docs/data/sell_rule_validation.json에 있다.

R1 비쌈: CAPE 백분위 ≥ 90 (검증 기준 미통과, 참고 정보)
R2 조정장 신호(표시 이름. 코드 키는 R2): S&P 500 종가가 200일 단순이동평균 미만이면서 최근 252거래일 고점 대비 낙폭 ≥ 10% (검증 통과)
R3 신용 불안: Baa−10년 국채 스프레드 백분위 ≥ 90 (검증 통과)
입력이 없거나 오래돼 쓰지 못하는 규칙은 켜짐/꺼짐을 추정하지 않고 판정 불가(None)로 둔다.
"""
import math
from typing import Optional

from score_engine import default_config
from score_engine.drawdown import drawdown_pct

# Keep the deployed rules usable by the dependency-free validation runners.
CAPE_PCT_THRESHOLD, BAA_PCT_THRESHOLD = 90.0, 90.0
DD_THRESHOLD, SMA_DAYS, HIGH_DAYS = 0.10, 200, 252
CUT_SINGLE = 0.20


def _signals(cape_percentile, credit_percentile, trend=None):
    out = {"thresholds": {"cape_percentile": CAPE_PCT_THRESHOLD, "credit_percentile": BAA_PCT_THRESHOLD,
                          "drawdown_pct": DD_THRESHOLD * 100, "sma_days": SMA_DAYS},
           "validated_cut_pp": int(CUT_SINGLE * 100)}
    out["R1"] = {"on": None if cape_percentile is None else bool(cape_percentile >= CAPE_PCT_THRESHOLD),
                 "value": cape_percentile, "validated": False}
    out["R3"] = {"on": None if credit_percentile is None else bool(credit_percentile >= BAA_PCT_THRESHOLD),
                 "value": credit_percentile, "validated": True}
    r2 = {"on": None, "validated": True}
    if trend:
        close, sma, high = trend
        dd = drawdown_pct(close, high)
        r2.update(on=bool(close < sma and dd >= DD_THRESHOLD * 100), close=close,
                  sma200=sma, high=high, drawdown_pct=dd)
    out["R2"] = r2
    return out


def compute(sp_close, cape_percentile: Optional[float], credit_percentile: Optional[float]) -> dict:
    trend = None
    if sp_close is not None:
        c = sp_close.dropna()
        c = c[c > 0]
        if len(c) >= HIGH_DAYS:
            close = float(c.iloc[-1])
            sma = float(c.tail(SMA_DAYS).mean())
            high = float(c.tail(HIGH_DAYS).max())
            trend = close, sma, high
    return _signals(cape_percentile, credit_percentile, trend)


def evidence_issue(payload):
    """Rebuild the three flags from their operands, never from the reported flags."""
    signals = payload.get("reduction_signals")
    inputs = payload.get("inputs")
    prices = payload.get("price_snapshot")
    details = payload.get("input_details")
    if not all(isinstance(obj, dict) for obj in (signals, inputs, prices, details)):
        return "missing signal evidence"
    source = details.get("drawdown_pct")
    trend = signals.get("R2")
    if not isinstance(source, dict) or not isinstance(trend, dict):
        return "missing trend evidence"
    close, high, sma = source.get("close"), source.get("high"), trend.get("sma200")
    cape, credit, dd = (inputs.get(k) for k in ("cape_percentile", "credit_spread_percentile", "drawdown_pct"))
    if not all(type(v) in (int, float) and math.isfinite(v)
               for v in (close, high, sma, cape, credit, dd, trend.get("drawdown_pct"))):
        return "invalid signal evidence"
    if not (type(prices.get("sp500_close")) in (float, int)
            and 0 < close <= high and 0 < sma <= high + 1e-10 and 0 <= cape <= 100 and 0 <= credit <= 100
            and close == prices.get("sp500_close") and source.get("date") == prices.get("sp500_date")
            and source.get("window") == HIGH_DAYS):
        return "inconsistent signal inputs"
    # Only a rounded tail of the 200 closes is public. The unseen closes must
    # be positive and cannot exceed the 252-session peak.
    series = prices.get("sp500_series")
    if (not isinstance(series, list) or not 10 <= len(series) <= SMA_DAYS
            or any(type(v) not in (int, float) or not math.isfinite(v)
                   or not 0 < v <= high + 0.000050001 for v in series)):
        return "invalid trend series"
    known = math.fsum(series)
    margin = len(series) * 0.000050001
    if not known - margin <= sma * SMA_DAYS <= known + margin + (SMA_DAYS - len(series)) * high:
        return "impossible moving average"
    expected = _signals(cape, credit, (close, sma, high))
    actual_dd = expected["R2"]["drawdown_pct"]
    # Accept legacy floating-point noise only within the very same allocation tier.
    tiers = default_config()["buy_rules"]["drawdown_overlay"]
    if (dd != trend["drawdown_pct"] or abs(dd - actual_dd) > 1e-12
            or any((dd >= t) != (actual_dd >= t) for t, _ in tiers)):
        return "drawdown inconsistent with prices"
    expected["R2"]["drawdown_pct"] = dd
    for key in ("R1", "R2", "R3"):
        record = signals.get(key)
        if not isinstance(record, dict):
            return f"missing signal {key}"
        for name, value in expected[key].items():
            if record.get(name) != value or isinstance(record[name], bool) != isinstance(value, bool):
                return f"inconsistent signal {key}.{name}"
    if any(signals.get(k) != expected[k] for k in ("thresholds", "validated_cut_pp")):
        return "inconsistent signal rules"
    return ""
