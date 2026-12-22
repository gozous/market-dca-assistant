"""
지표별 순수 계산 함수.

규칙:
- 외부 상태(파일, 네트워크, 시간)를 참조하지 않는다. 입력값 + config만으로 결정된다.
- 각 함수는 IndicatorResult(score, max_score, reason, raw_value)를 반환한다.
- reason은 사람이 읽는 설명 문자열로, "왜 이 점수인지"를 항상 답할 수 있어야 한다(Explainability 원칙).
"""

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass
class IndicatorResult:
    score: float
    max_score: float
    reason: str
    raw_value: float


def _clip(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _interp_buckets(x: float, buckets: List[List[float]]) -> float:
    """
    buckets: [[x0,y0],[x1,y1],...] x 오름차순.
    x가 x0보다 작으면 y0, 마지막보다 크면 마지막 y로 clip. 구간 내부는 선형 보간.
    """
    if x <= buckets[0][0]:
        return buckets[0][1]
    if x >= buckets[-1][0]:
        return buckets[-1][1]
    for (x0, y0), (x1, y1) in zip(buckets, buckets[1:]):
        if x0 <= x <= x1:
            if x1 == x0:
                return y1
            ratio = (x - x0) / (x1 - x0)
            return y0 + ratio * (y1 - y0)
    return buckets[-1][1]


def technical_score(drawdown_pct: float, cfg: Dict[str, Any]) -> IndicatorResult:
    """52주 최고가 대비 하락률(%, 양수)이 클수록 점수가 높다."""
    tcfg = cfg["technical"]
    score = _clip(_interp_buckets(drawdown_pct, tcfg["buckets"]), 0, tcfg["max_score"])
    reason = f"최근 1년 최고가보다 {drawdown_pct:.1f}% 낮은 가격이에요"
    return IndicatorResult(score, tcfg["max_score"], reason, drawdown_pct)


def valuation_score(cape_percentile: float, cfg: Dict[str, Any]) -> IndicatorResult:
    """
    CAPE(Shiller PE)의 "역사 전체 시계열 대비 백분위"(0~100). 100에 가까울수록 역사상
    가장 비쌌던 구간, 0에 가까울수록 가장 쌌던 구간이다. 단순 평균 대비 프리미엄 방식은
    수십 년간의 구조적 레벨 변화를 무시해 오래 0점에 눌러붙는 문제가 있어 percentile로 교체.
    """
    vcfg = cfg["valuation"]
    max_score = vcfg["max_score"]
    score = _clip((100 - cape_percentile) / 100 * max_score, 0, max_score)
    if cape_percentile >= 50:
        desc = f"비싼 편이에요(최근 {vcfg['lookback_years']}년 중 상위 {100 - cape_percentile:.0f}%)"
    else:
        desc = f"저렴한 편이에요(최근 {vcfg['lookback_years']}년 중 하위 {cape_percentile:.0f}%)"
    reason = f"최근 {vcfg['lookback_years']}년 주가 수준과 비교하면 지금은 {desc}"
    return IndicatorResult(score, max_score, reason, cape_percentile)


def fear_greed_score(index_value: float, cfg: Dict[str, Any]) -> IndicatorResult:
    """
    Fear & Greed 지수(0~100). 낮을수록(공포) 점수가 높다.
    입력은 CNN이 발표한 실제 값이어야 한다. 규칙 v2(2026-10-26)부터 VIX 추정값이나 중립값은 쓰지 않는다
    (조회에 실패하면 compute_daily.py가 점수 산출 불가로 처리하고 이 함수를 부르지 않는다).
    """
    fcfg = cfg["fear_greed"]
    max_score = fcfg["max_score"]
    score = _interp_buckets(index_value, [[b[0], b[1]] for b in fcfg["buckets"]])
    label_kr = _fear_greed_label_kr(index_value)
    reason = f"지금 투자 심리는 '{label_kr}' 상태예요"
    return IndicatorResult(score, max_score, reason, index_value)


def _fear_greed_label_kr(v: float) -> str:
    # Same displayed integer as the page. The score and warnings still use raw v.
    n = int(v + 0.5)
    for limit, text in ((24, "극단적 공포"), (44, "공포"), (55, "중립"), (75, "탐욕")):
        if n <= limit:
            return text
    return "극단적 탐욕"


def rate_credit_score(credit_spread_percentile: float, cfg: Dict[str, Any]) -> IndicatorResult:
    """
    Moody's Baa 회사채 수익률 − 10년 국채 수익률(FRED BAA10Y, 1986~)의 "전체 이력 대비 백분위"(0~100). 규칙 v5부터 이 지표를 쓴다.
    100에 가까울수록 1986년 이후 스프레드가 가장 넓었던(신용시장이 가장 불안했던) 구간 —
    다른 지표들과 동일하게 "시장이 불안해질수록 매수 기회 점수 상승" 방향으로 맞춤.
    """
    rcfg = cfg["rate_credit"]
    max_score = rcfg["max_score"]
    score = _clip(credit_spread_percentile / 100 * max_score, 0, max_score)
    if credit_spread_percentile >= 50:
        desc = f"불안한 편이에요(1986년 이후 상위 {100 - credit_spread_percentile:.0f}%)"
    else:
        desc = f"안정적인 편이에요(1986년 이후 하위 {credit_spread_percentile:.0f}%)"
    reason = f"회사채 시장 분위기는 {desc}"
    return IndicatorResult(score, max_score, reason, credit_spread_percentile)


def macro_score(ism_value: float, cfg: Dict[str, Any]) -> IndicatorResult:
    """
    제조업 활동 지수(기본값: 필라델피아 연은 지수, ISM 대체 프록시)가 중립선 아래로
    갈수록 경기 둔화 -> 점수 상승. 인자명은 하위호환을 위해 ism_value로 유지.
    """
    mcfg = cfg["macro"]
    max_score = mcfg["max_score"]
    neutral = mcfg["ism_neutral"]
    rng = mcfg["range"]
    score = _clip((neutral - ism_value) / rng * max_score + max_score / 2, 0, max_score)
    phase = "악화 응답 우위" if ism_value < neutral else "개선 응답 우위" if ism_value > neutral else "개선과 악화 응답이 같은 수준"
    reason = f"필라델피아 연은 지역 제조업 조사에서 {phase}입니다"
    return IndicatorResult(score, max_score, reason, ism_value)


def flow_score(net_flow_index: float, cfg: Dict[str, Any]) -> IndicatorResult:
    """ETF/기관/외국인 순유입 지수. 순유출(음수)일수록 매수 기회 점수 상승."""
    fcfg = cfg["flow"]
    max_score = fcfg["max_score"]
    rng = fcfg["range"]
    score = _clip(max_score / 2 - (net_flow_index / rng) * (max_score / 2), 0, max_score)
    direction = "유입" if net_flow_index >= 0 else "유출"
    reason = f"ETF·기관 순{direction} {abs(net_flow_index):.0f}"
    return IndicatorResult(score, max_score, reason, net_flow_index)
